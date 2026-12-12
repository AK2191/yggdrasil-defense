#include "PenCanvas.h"

#include <QGuiApplication>
#include <QPainter>
#include <QQuickWindow>
#include <QTabletEvent>

namespace remarkable {

namespace {
constexpr qsizetype maxMarks = 12000;
}

PenCanvas::PenCanvas()
{
    QCoreApplication::instance()->installEventFilter(this);
    connect(this, &QQuickItem::visibleChanged, this, [this] {
        if (!isVisible()) {
            m_capturing = false;
            m_insideStroke = false;
        }
    });
}

void PenCanvas::attach(QQuickItem *surface)
{
    if (!surface || parentItem()) {
        return;
    }
    setParentItem(surface);
    const auto resize = [this, surface] { setSize(surface->size()); };
    connect(surface, &QQuickItem::widthChanged, this, resize);
    connect(surface, &QQuickItem::heightChanged, this, resize);
    resize();
}

void PenCanvas::paint(QPainter *painter)
{
    painter->setRenderHint(QPainter::Antialiasing);
    painter->setPen(QPen(QColor("#20211f"), 3, Qt::SolidLine, Qt::RoundCap));
    for (const auto &mark : m_marks) {
        if (mark.isNull()) {
            painter->drawPoint(mark.p1());
        } else {
            painter->drawLine(mark);
        }
    }
}

void PenCanvas::clearInk()
{
    m_marks.clear();
    m_insideStroke = false;
    m_strokeCount = 0;
    setTabletStatus(TabletStatus::NoEvent);
    emit strokeCountChanged();
    if (m_inkFull) {
        m_inkFull = false;
        emit inkFullChanged();
    }
    update();
}

QString PenCanvas::tabletStatusText() const
{
    switch (m_tabletStatus) {
    case TabletStatus::NoEvent: return QStringLiteral("Kein Tablet-Ereignis. Ziehe mit der Stiftspitze eine kurze Linie.");
    case TabletStatus::Proximity: return QStringLiteral("Tablet-Ereignis erkannt · Stift in Nähe, Position unbekannt.");
    case TabletStatus::Outside: return QStringLiteral("Tablet-Ereignis erkannt · außerhalb der Fläche.");
    case TabletStatus::Inside: return QStringLiteral("Tablet-Ereignis erkannt · Stift in der Fläche.");
    }
    return {};
}

void PenCanvas::setTabletStatus(TabletStatus status)
{
    if (m_tabletStatus != status) {
        m_tabletStatus = status;
        emit tabletStatusChanged();
    }
}

void PenCanvas::addMark(const QPointF &from, const QPointF &to)
{
    m_marks.append(QLineF(from, to));
    if (m_marks.size() == maxMarks) {
        m_inkFull = true;
        emit inkFullChanged();
    }
    update();
}

bool PenCanvas::eventFilter(QObject *watched, QEvent *event)
{
    auto *target = window();
    if (!target || !isVisible()) {
        return false;
    }
    const bool ownWindow = watched == target;
    const auto type = event->type();
    if (ownWindow && type == QEvent::WindowDeactivate) {
        m_capturing = false;
        m_insideStroke = false;
    }
    const bool proximity = type == QEvent::TabletEnterProximity || type == QEvent::TabletLeaveProximity;
    if (!proximity && type != QEvent::TabletPress && type != QEvent::TabletMove && type != QEvent::TabletRelease) {
        return false;
    }
    const bool focusedApplication = watched == QCoreApplication::instance() && QGuiApplication::focusWindow() == target;
    if (!ownWindow && !focusedApplication) {
        return false;
    }
    if (proximity) {
        if (m_tabletStatus == TabletStatus::NoEvent) {
            setTabletStatus(TabletStatus::Proximity);
        }
        if (type == QEvent::TabletLeaveProximity) {
            m_capturing = false;
            m_insideStroke = false;
        }
        return false;
    }
    auto *tablet = static_cast<QTabletEvent *>(event);
    // At application scope there is no window-local position. Use the global point.
    const QPointF scenePoint = ownWindow ? tablet->position()
        : tablet->globalPosition() - QPointF(target->mapToGlobal(QPoint()));
    const QPointF point = mapFromScene(scenePoint);
    const bool inside = contains(point);
    setTabletStatus(inside ? TabletStatus::Inside : TabletStatus::Outside);
    if (type == QEvent::TabletPress) {
        const auto pointer = tablet->pointerType();
        const bool penTip = pointer == QPointingDevice::PointerType::Pen
            || (pointer != QPointingDevice::PointerType::Eraser && pointer != QPointingDevice::PointerType::Finger
                && tablet->pointingDevice()->type() == QInputDevice::DeviceType::Stylus);
        m_capturing = inside && penTip && (tablet->button() == Qt::LeftButton || tablet->pressure() > 0);
        m_insideStroke = m_capturing && !m_inkFull;
        if (m_insideStroke) {
            m_lastPoint = point;
            addMark(point, point);
            ++m_strokeCount;
            emit strokeCountChanged();
        }
    } else if (m_capturing) {
        if (!inside || m_inkFull) {
            m_insideStroke = false;
        }
        if (m_insideStroke && point != m_lastPoint) {
            addMark(m_lastPoint, point);
            m_lastPoint = point;
        }
    }
    if (!m_capturing) {
        return false;
    }
    if (type == QEvent::TabletRelease) {
        m_capturing = false;
        m_insideStroke = false;
    }
    tablet->accept();
    return true;
}

} // namespace remarkable
