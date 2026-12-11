#include "AppController.h"

#include <QTimer>

namespace remarkable {

AppController::AppController(QObject *parent)
    : QObject(parent)
{
    setAnswerDefaults();
}

QString AppController::workflowState() const
{
    return stateName(m_state);
}

QString AppController::stateLabel() const
{
    return stateLabelFor(m_state);
}

QString AppController::statusText() const
{
    return statusTextFor(m_state);
}

QString AppController::pageId() const
{
    return QStringLiteral("page-12");
}

QString AppController::pageTitle() const
{
    return QStringLiteral("Kundentermin");
}

QString AppController::layoutMode() const
{
    return m_layoutMode;
}

void AppController::setLayoutMode(const QString &mode)
{
    const QString normalized = (mode == QStringLiteral("side") || mode == QStringLiteral("continuation"))
        ? mode
        : QStringLiteral("below");
    if (m_layoutMode == normalized) {
        return;
    }
    m_layoutMode = normalized;
    emit layoutModeChanged();

    if (m_state == State::AnswerBelow || m_state == State::Continuation) {
        setState(m_layoutMode == QStringLiteral("continuation") ? State::Continuation : State::AnswerBelow);
    }
}

QString AppController::answerTitle() const
{
    return m_answerTitle;
}

QString AppController::answerMarkdown() const
{
    return m_answerMarkdown;
}

QString AppController::confidence() const
{
    return m_confidence;
}

bool AppController::busy() const
{
    return m_state == State::Processing;
}

bool AppController::hasAnswer() const
{
    return m_state == State::AnswerBelow || m_state == State::Continuation;
}

void AppController::generateAnswer()
{
    if (busy()) {
        return;
    }
    setState(State::SelectPage);
}

void AppController::confirmSelection()
{
    if (m_state != State::SelectPage) {
        return;
    }

    setState(State::Processing);
    const quint64 requestGeneration = ++m_requestGeneration;

    // Stage A is deliberately local. The future backend client will replace
    // this timer with an authenticated request and keep the API key off-device.
    QTimer::singleShot(700, this, [this, requestGeneration]() {
        if (requestGeneration != m_requestGeneration || m_state != State::Processing) {
            return;
        }
        setState(m_layoutMode == QStringLiteral("continuation")
                     ? State::Continuation
                     : State::AnswerBelow);
    });
}

void AppController::simulateNoSpace()
{
    if (busy()) {
        return;
    }
    m_layoutMode = QStringLiteral("continuation");
    emit layoutModeChanged();
    setState(State::Continuation);
}

void AppController::simulateError()
{
    if (busy()) {
        return;
    }
    setState(State::Error);
}

void AppController::discardAnswer()
{
    if (!hasAnswer()) {
        return;
    }
    setState(State::Ready);
}

void AppController::reset()
{
    ++m_requestGeneration;
    m_layoutMode = QStringLiteral("below");
    emit layoutModeChanged();
    setState(State::Ready);
}

void AppController::setState(State state)
{
    if (m_state == state) {
        return;
    }
    const bool wasBusy = busy();
    const bool hadAnswer = hasAnswer();
    m_state = state;
    emit workflowStateChanged();
    emit stateLabelChanged();
    emit statusTextChanged();
    if (wasBusy != busy()) {
        emit busyChanged();
    }
    if (hadAnswer != hasAnswer()) {
        emit answerChanged();
    }
}

QString AppController::stateName(State state)
{
    switch (state) {
    case State::Ready: return QStringLiteral("ready");
    case State::SelectPage: return QStringLiteral("select_page");
    case State::Processing: return QStringLiteral("processing");
    case State::AnswerBelow: return QStringLiteral("answer_below");
    case State::Continuation: return QStringLiteral("continuation");
    case State::Error: return QStringLiteral("error");
    }
    return QStringLiteral("error");
}

QString AppController::stateLabelFor(State state)
{
    switch (state) {
    case State::Ready: return QStringLiteral("Bereit");
    case State::SelectPage: return QStringLiteral("Seite auswählen");
    case State::Processing: return QStringLiteral("Wird verarbeitet");
    case State::AnswerBelow: return QStringLiteral("Antwort verfügbar");
    case State::Continuation: return QStringLiteral("Fortsetzungsseite");
    case State::Error: return QStringLiteral("Fehler");
    }
    return QStringLiteral("Fehler");
}

QString AppController::statusTextFor(State state)
{
    switch (state) {
    case State::Ready: return QStringLiteral("Seite 12 ist ausgewählt. Die Originalhandschrift bleibt unverändert.");
    case State::SelectPage: return QStringLiteral("Prüfe Seite 12 und bestätige die bewusste Verarbeitung.");
    case State::Processing: return QStringLiteral("Lokaler Mock: Paper-Pro-App → Backend → OpenAI-API.");
    case State::AnswerBelow: return QStringLiteral("Die Mock-Antwort kann unterhalb der Originalnotiz eingefügt werden.");
    case State::Continuation: return QStringLiteral("Kein Platz – Antwort wird auf Seite 13 fortgeführt. Original bleibt unverändert.");
    case State::Error: return QStringLiteral("Fehler. Bitte Auswahl prüfen und erneut versuchen.");
    }
    return QStringLiteral("Unbekannter Zustand.");
}

void AppController::setAnswerDefaults()
{
    m_answerTitle = QStringLiteral("Vorbereitung für den Kundentermin");
    m_answerMarkdown = QStringLiteral(
        "Bereite dich mit einer kurzen Checkliste vor:\n"
        "• Ziel und gewünschtes Ergebnis notieren.\n"
        "• Die wichtigsten Fragen vorbereiten.\n"
        "• Relevante Unterlagen bereitlegen.");
    m_confidence = QStringLiteral("high");
}

} // namespace remarkable
