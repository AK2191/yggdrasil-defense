#include "AppController.h"
#include "PenCanvas.h"

#include <QGuiApplication>
#include <QPainter>
#include <QPointingDevice>
#include <QQmlComponent>
#include <QQmlContext>
#include <QQmlEngine>
#include <QQuickItem>
#include <QQuickWindow>
#include <QTabletEvent>
#include <QTemporaryDir>
#include <QTest>

#include <memory>

namespace {

QQuickItem *findItem(QQuickItem *root, const QString &name)
{
    if (root->objectName() == name) {
        return root;
    }
    for (QQuickItem *child : root->childItems()) {
        if (auto *match = findItem(child, name)) {
            return match;
        }
    }
    return nullptr;
}

QPoint tapPosition(QQuickItem *button, QQuickItem *viewport)
{
    auto *contentItem = viewport->property("contentItem").value<QQuickItem *>();
    if (button->parentItem() && contentItem && contentItem->isAncestorOf(button)) {
        const qreal y = button->mapToItem(contentItem, QPointF()).y();
        const qreal maxScroll = qMax(0.0, viewport->property("contentHeight").toReal() - viewport->height());
        viewport->setProperty("contentY", qBound(0.0, y - 5, maxScroll));
        QCoreApplication::processEvents();
    }
    return button->mapToScene(QPointF(button->width() / 2, button->height() / 2)).toPoint();
}

} // namespace

class TouchUiTest final : public QObject
{
    Q_OBJECT

private slots:
    void touchAndMouseReachActions();
};

void TouchUiTest::touchAndMouseReachActions()
{
    QTemporaryDir fixture;
    QVERIFY(fixture.isValid());
    qputenv("KI_NOTEBOOK_XOCHITL_ROOT", fixture.path().toUtf8());
    qputenv("KI_NOTEBOOK_SIDECAR", "1");
    remarkable::AppController controller;
    remarkable::PenCanvas penCanvas;
    QQmlEngine engine;
    engine.rootContext()->setContextProperty("appController", &controller);
    engine.rootContext()->setContextProperty("penCanvas", &penCanvas);
    engine.rootContext()->setContextProperty("startPenTest", false);
    bool quitRequested = false;
    connect(&engine, &QQmlEngine::quit, this, [&quitRequested] { quitRequested = true; });
    QQmlComponent component(&engine, QUrl::fromLocalFile(QStringLiteral(NOTEBOOK_QML_PATH)));
    QVERIFY2(component.isReady(), qPrintable(component.errorString()));
    const std::unique_ptr<QObject> windowObject(component.create());
    auto *window = qobject_cast<QQuickWindow *>(windowObject.get());
    QVERIFY2(window, qPrintable(component.errorString()));
    window->setVisibility(QWindow::Windowed);
    window->resize(760, 600);
    QVERIFY(QTest::qWaitForWindowExposed(window));
    auto *content = window->contentItem();
    auto *viewport = findItem(content, "toolsViewport");
    QVERIFY(viewport);
    QVERIFY(viewport->property("contentHeight").toReal() > viewport->height());
    auto *touch = QTest::createTouchDevice();

    const auto tap = [&](const char *name, bool expectEnabled, bool mouse = false) {
        auto *button = findItem(content, QString::fromLatin1(name));
        QVERIFY2(button, name);
        QVERIFY2(button->isVisible(), name);
        QVERIFY2(button->width() >= 48 && button->height() >= 48, name);
        QCOMPARE(button->isEnabled(), expectEnabled);
        const QPoint pos = tapPosition(button, viewport);
        QVERIFY2(QRect(QPoint(), window->size()).contains(pos), name);
        const QString label = button->property("label").toString();
        const QVariant previous = window->property("lastInput");
        if (mouse) {
            QTest::mouseClick(window, Qt::LeftButton, Qt::NoModifier, pos);
        } else {
            QTest::touchEvent(window, touch).press(0, pos, window);
            QTest::touchEvent(window, touch).release(0, pos, window);
        }
        if (expectEnabled) {
            QCOMPARE(window->property("lastInput").toString(), label);
        } else {
            QCOMPARE(window->property("lastInput"), previous);
        }
    };

    tap("discardButton", false);
    tap("layout-side", true);
    QCOMPARE(controller.layoutMode(), QStringLiteral("side"));
    tap("previewButton", true, true);
    QCOMPARE(controller.workflowState(), QStringLiteral("select_page"));
    tap("cancelButton", true);
    QCOMPARE(controller.workflowState(), QStringLiteral("aborted"));
    tap("previewButton", true);
    tap("confirmButton", true);
    QVERIFY(controller.busy());
    tap("layout-below", false);
    QTRY_VERIFY(controller.hasAnswer());
    tap("discardButton", true);
    QVERIFY(!controller.hasAnswer());
    tap("scanButton", true);
    QCOMPARE(controller.pageSourceMode(), QStringLiteral("device"));
    QCOMPARE(controller.workflowState(), QStringLiteral("error"));
    tap("noSpaceButton", false);
    tap("mockButton", true);
    QCOMPARE(controller.pageSourceMode(), QStringLiteral("mock"));
    tap("noSpaceButton", true);
    QCOMPARE(controller.workflowState(), QStringLiteral("continuation"));
    tap("errorButton", true);
    QCOMPARE(controller.workflowState(), QStringLiteral("error"));
    tap("emptyButton", true);
    QCOMPARE(controller.workflowState(), QStringLiteral("empty"));
    tap("resetButton", true);
    QCOMPARE(controller.workflowState(), QStringLiteral("ready"));

    tap("penTestButton", true);
    auto *surface = findItem(content, "inkSurface");
    QVERIFY(surface && surface->isVisible());
    auto *status = findItem(content, "penStatus");
    QVERIFY(status);
    using TabletStatus = remarkable::PenCanvas::TabletStatus;
    const QPointF localPoint(20, 20);
    const QPointF start = surface->mapToScene(localPoint);
    const QPointF end = surface->mapToScene(localPoint + QPointF(20, 0));
    const QPoint touchPoint = start.toPoint();
    QTest::touchEvent(window, touch).press(0, touchPoint, window);
    QTest::touchEvent(window, touch).release(0, touchPoint, window);
    QCOMPARE(penCanvas.strokeCount(), 0);
    QCOMPARE(penCanvas.tabletStatus(), TabletStatus::NoEvent);
    QVERIFY(status->property("text").toString().contains("Kein Tablet-Ereignis"));

    const QPointingDevice pen("Test stylus", 100, QInputDevice::DeviceType::Stylus,
        QPointingDevice::PointerType::Pen, QInputDevice::Capability::Position | QInputDevice::Capability::Pressure, 1, 1);
    const auto tablet = [&](QObject *receiver, QEvent::Type type, QPointF pos, Qt::MouseButton changed, Qt::MouseButtons held) {
        const QPointF local = receiver == window ? pos : QPointF();
        QTabletEvent event(type, &pen, local, pos + window->mapToGlobal(QPoint()),
            held == Qt::NoButton ? 0.0 : 0.5, 0, 0, 0, 0, 0, Qt::NoModifier, changed, held);
        QCoreApplication::sendEvent(receiver, &event);
    };
    window->requestActivate();
    QTRY_COMPARE(QGuiApplication::focusWindow(), static_cast<QWindow *>(window));
    auto *application = QCoreApplication::instance();
    tablet(application, QEvent::TabletEnterProximity, {}, Qt::NoButton, Qt::NoButton);
    QCOMPARE(penCanvas.tabletStatus(), TabletStatus::Proximity);
    tablet(application, QEvent::TabletPress, QPointF(4, 4), Qt::LeftButton, Qt::LeftButton);
    QCOMPARE(penCanvas.tabletStatus(), TabletStatus::Outside);
    QCOMPARE(penCanvas.strokeCount(), 0);
    QVERIFY(status->property("text").toString().contains(QStringLiteral("außerhalb")));
    tablet(window, QEvent::TabletMove, start, Qt::NoButton, Qt::NoButton);
    QCOMPARE(penCanvas.tabletStatus(), TabletStatus::Inside);
    QCOMPARE(penCanvas.strokeCount(), 0);
    tablet(application, QEvent::TabletPress, start, Qt::LeftButton, Qt::LeftButton);
    tablet(window, QEvent::TabletMove, end, Qt::NoButton, Qt::LeftButton);
    tablet(application, QEvent::TabletRelease, end, Qt::LeftButton, Qt::NoButton);
    QCOMPARE(penCanvas.strokeCount(), 1);
    QImage ink(60, 60, QImage::Format_ARGB32_Premultiplied);
    ink.fill(Qt::transparent);
    {
        QPainter painter(&ink);
        penCanvas.paint(&painter);
    }
    QVERIFY(qAlpha(ink.pixel(30, 20)) > 0);
    QCOMPARE(qAlpha(ink.pixel(30, 40)), 0);
    tap("previewButton", true);
    QCOMPARE(penCanvas.strokeCount(), 0);
    QCOMPARE(penCanvas.tabletStatus(), TabletStatus::NoEvent);
    {
        QWindow other;
        other.show();
        other.requestActivate();
        QTRY_COMPARE(QGuiApplication::focusWindow(), &other);
        tablet(&other, QEvent::TabletPress, start, Qt::LeftButton, Qt::LeftButton);
        tablet(application, QEvent::TabletPress, start, Qt::LeftButton, Qt::LeftButton);
        QCOMPARE(penCanvas.tabletStatus(), TabletStatus::NoEvent);
        QCOMPARE(penCanvas.strokeCount(), 0);
    }
    window->requestActivate();
    QTRY_COMPARE(QGuiApplication::focusWindow(), static_cast<QWindow *>(window));
    tap("penTestButton", true);
    QVERIFY(!surface->isVisible());
    tap("returnButton", true);
    QVERIFY(quitRequested);
}

QTEST_MAIN(TouchUiTest)
#include "test_touch_ui.moc"
