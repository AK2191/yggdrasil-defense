#include "AppController.h"

#include <QCoreApplication>
#include <QEventLoop>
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
}
