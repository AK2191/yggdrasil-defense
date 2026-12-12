#include "AppController.h"

#include <QCoreApplication>
#include <QEventLoop>
#include <QFile>
#include <QTemporaryDir>
#include <QTimer>

namespace {

void check(bool condition, const char *description)
{
    if (!condition) {
        qFatal("%s", description);
    }
}

void waitForCompletion(remarkable::AppController &controller)
{
    QEventLoop loop;
    QObject::connect(&controller, &remarkable::AppController::busyChanged, &loop, &QEventLoop::quit);
    QTimer::singleShot(3000, &loop, &QEventLoop::quit);
    if (controller.busy()) {
        loop.exec();
    }
    check(!controller.busy(), "The offline result did not complete");
}

void allowStaleCallback()
{
    QEventLoop loop;
    QTimer::singleShot(850, &loop, &QEventLoop::quit);
    loop.exec();
}

} // namespace

int main(int argc, char **argv)
{
    QCoreApplication app(argc, argv);
    remarkable::AppController controller;
    const auto originalPage = controller.pageId();
    check(controller.workflowState() == "ready" && controller.answerTitle().isEmpty(), "Unexpected initial state");

    for (const QString &layout : {QStringLiteral("below"), QStringLiteral("side"), QStringLiteral("continuation")}) {
        controller.setLayoutMode(layout);
        controller.generateAnswer();
        check(controller.workflowState() == "select_page" && !controller.hasAnswer(), "Confirmation must precede processing");
        controller.confirmSelection();
        check(controller.busy() && !controller.hasAnswer(), "Processing must precede the answer");
        waitForCompletion(controller);
        check(controller.hasAnswer() && controller.layoutMode() == layout, "The demo answer must preserve the layout");
        check(controller.workflowState() == (layout == "continuation" ? "continuation" : "answer_below"),
              "Unexpected state for the requested layout");
        check(controller.answerTitle() == "Lokaler Stroke-Mock" && controller.answerMarkdown().contains("Keine OCR-"),
              "The response text must come from the offline backend");
        controller.discardAnswer();
        check(controller.workflowState() == "ready" && controller.answerMarkdown().isEmpty(), "Discard must clear the answer");
    }

    controller.simulateNoSpace();
    check(controller.workflowState() == "continuation" && controller.hasAnswer(), "No-space demo must show a continuation");
    controller.simulateEmpty();
    check(controller.workflowState() == "empty" && !controller.hasAnswer() && controller.answerTitle().isEmpty(),
          "No-lines result must clear the previous answer");
    controller.simulateError();
    check(controller.workflowState() == "error" && controller.statusText().contains(QStringLiteral("Zeitüberschreitung")),
          "Timeout must show a useful error");

    controller.generateAnswer();
    controller.cancelProcessing();
    controller.confirmSelection();
    check(controller.workflowState() == "aborted" && !controller.busy(), "Selection should be cancellable");
    controller.generateAnswer();
    controller.confirmSelection();
    controller.cancelProcessing();
    allowStaleCallback();
    check(controller.workflowState() == "aborted" && !controller.hasAnswer(), "A cancelled callback must stay cancelled");

    controller.generateAnswer();
    controller.confirmSelection();
    controller.reset();
    allowStaleCallback();
    check(controller.workflowState() == "ready" && !controller.hasAnswer(), "Reset must invalidate processing");
    check(controller.pageId() == originalPage && controller.pageSourceMode() == "mock", "The page selection must remain intact");

    QTemporaryDir fixture;
    check(fixture.isValid(), "A temporary fixture directory is required");
    const QString candidatePath = fixture.filePath("sensitive-name.rm");
    QFile candidate(candidatePath);
    check(candidate.open(QIODevice::WriteOnly), "Could not create fixture");
    check(candidate.write("opaque bytes") == 12, "Could not write fixture");
    candidate.close();
    qputenv("KI_NOTEBOOK_XOCHITL_ROOT", fixture.path().toUtf8());
    qunsetenv("KI_NOTEBOOK_SIDECAR");
    remarkable::AppController standalone;
    standalone.useDevicePageSource();
    check(standalone.workflowState() == "error" && standalone.pageSourceMode() == "mock",
          "Standalone mode must refuse the device scan");
    qputenv("KI_NOTEBOOK_SIDECAR", "1");
    remarkable::AppController sidecar;
    check(sidecar.sidecarSession() && sidecar.pageSourceMode() == "mock",
          "Launcher sessions start with the offline mock");
    sidecar.useDevicePageSource();
    check(sidecar.workflowState() == "ready" && sidecar.pageId() == "candidate", "Metadata scan must find the fixture");
    check(!sidecar.pageCaptureStatus().contains(candidatePath) && !sidecar.pageId().contains("sensitive-name"),
          "Fixture path and identifier must not reach the UI");
    sidecar.generateAnswer();
    sidecar.confirmSelection();
    check(sidecar.workflowState() == "error" && !sidecar.hasAnswer() && !sidecar.busy(),
          "An unverified candidate must not trigger processing");
    check(candidate.open(QIODevice::ReadOnly) && candidate.readAll() == "opaque bytes",
          "The fixture must remain intact");
    candidate.close();
    qputenv("KI_NOTEBOOK_XOCHITL_ROOT", fixture.filePath("missing").toUtf8());
    sidecar.useDevicePageSource();
    check(sidecar.workflowState() == "error" && sidecar.pageId().isEmpty(),
          "Failed scan must discard stale metadata");
    sidecar.useMockPageSource();
    check(sidecar.workflowState() == "ready" && sidecar.pageId() == originalPage, "Mock fallback must restore the demo");
}
