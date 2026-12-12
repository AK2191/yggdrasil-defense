#include <QGuiApplication>
#include <QQmlApplicationEngine>
#include <QQmlContext>

#include "src/AppController.h"
#include "src/PenCanvas.h"

int main(int argc, char *argv[])
{
    QGuiApplication app(argc, argv);
    app.setApplicationName(QStringLiteral("KI-Notizbuch"));
    app.setOrganizationName(QStringLiteral("RemarkableAiNotebook"));

    remarkable::AppController controller;
    remarkable::PenCanvas penCanvas;
    QQmlApplicationEngine engine;
    engine.rootContext()->setContextProperty(QStringLiteral("appController"), &controller);
    engine.rootContext()->setContextProperty(QStringLiteral("penCanvas"), &penCanvas);
    engine.rootContext()->setContextProperty(QStringLiteral("startPenTest"),
        qEnvironmentVariable("KI_NOTEBOOK_START_PEN_TEST") == QStringLiteral("1"));

    QObject::connect(
        &engine,
        &QQmlApplicationEngine::objectCreationFailed,
        &app,
        []() { QCoreApplication::exit(-1); },
        Qt::QueuedConnection);

    engine.loadFromModule(QStringLiteral("RemarkableAiNotebook"), QStringLiteral("Main"));
    return app.exec();
}
