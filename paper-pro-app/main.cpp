#include <QGuiApplication>
#include <QQmlApplicationEngine>
#include <QQmlContext>

#include "src/AppController.h"

int main(int argc, char *argv[])
{
    QGuiApplication app(argc, argv);
    app.setApplicationName(QStringLiteral("KI-Notizbuch"));
    app.setOrganizationName(QStringLiteral("RemarkableAiNotebook"));

    QQmlApplicationEngine engine;
    remarkable::AppController controller;
    engine.rootContext()->setContextProperty(QStringLiteral("appController"), &controller);

    QObject::connect(
        &engine,
        &QQmlApplicationEngine::objectCreationFailed,
        &app,
        []() { QCoreApplication::exit(-1); },
        Qt::QueuedConnection);

    engine.loadFromModule(QStringLiteral("RemarkableAiNotebook"), QStringLiteral("Main"));
    return app.exec();
}
