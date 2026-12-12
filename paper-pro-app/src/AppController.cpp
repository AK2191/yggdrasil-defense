#include "AppController.h"
#include "OfflineDemoData.h"

#include <QJsonDocument>
#include <QJsonObject>
#include <QTimer>

namespace remarkable {

AppController::AppController(QObject *parent)
    : QObject(parent)
    , m_pageSource(std::make_unique<MockPageSource>())
    , m_sidecarSession(qEnvironmentVariable("KI_NOTEBOOK_SIDECAR") == QStringLiteral("1"))
{
    const PageSourceResult result = readCurrentPage();
    m_pageCaptureStatus = result.message;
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
    if (!m_errorDetail.isEmpty() && m_state == State::Error) {
        return m_errorDetail;
    }
    return statusTextFor(m_state);
}

QString AppController::pageId() const
{
    return m_currentPage.pageId;
}

QString AppController::pageTitle() const
{
    return m_currentPage.title;
}

QString AppController::pageSourceMode() const
{
    return m_pageSource ? m_pageSource->mode() : QStringLiteral("unavailable");
}

QString AppController::pageCaptureStatus() const
{
    return m_pageCaptureStatus;
}

bool AppController::sidecarSession() const
{
    return m_sidecarSession;
}

QString AppController::layoutMode() const
{
    return m_layoutMode;
}

void AppController::setLayoutMode(const QString &mode)
{
    if (busy()) {
        return;
    }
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

    if (pageSourceMode() == QStringLiteral("device")) {
        m_errorDetail = QStringLiteral(
            "Die geöffnete Xochitl-Seite lässt sich hier nicht bestätigen. "
            "Der Seitencheck liefert nur Metadaten. Für eine Antwortvorschau die Mock-Quelle wählen.");
        setState(State::Error);
        return;
    }

    m_errorDetail.clear();
    setState(State::Processing);
    const quint64 requestGeneration = ++m_requestGeneration;

    // Let the user exercise cancellation before applying the embedded result.
    QTimer::singleShot(700, this, [this, requestGeneration]() {
        if (requestGeneration != m_requestGeneration || m_state != State::Processing) {
            return;
        }
        if (m_layoutMode == QStringLiteral("continuation")) {
            applyOfflineResult(offline_demo::continuation);
        } else if (m_layoutMode == QStringLiteral("side")) {
            applyOfflineResult(offline_demo::side);
        } else {
            applyOfflineResult(offline_demo::below);
        }
    });
}

void AppController::simulateNoSpace()
{
    if (busy() || pageSourceMode() != QStringLiteral("mock")) {
        return;
    }
    applyOfflineResult(offline_demo::continuation);
}

void AppController::simulateError()
{
    if (busy() || pageSourceMode() != QStringLiteral("mock")) {
        return;
    }
    applyOfflineResult(offline_demo::failure);
}

void AppController::simulateEmpty()
{
    if (!busy() && pageSourceMode() == QStringLiteral("mock")) {
        applyOfflineResult(offline_demo::empty);
    }
}

void AppController::cancelProcessing()
{
    if (busy() || m_state == State::SelectPage) {
        ++m_requestGeneration;
        setState(State::Aborted);
    }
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
    m_errorDetail.clear();
    m_layoutMode = QStringLiteral("below");
    emit layoutModeChanged();
    setState(State::Ready);
}

void AppController::useMockPageSource()
{
    if (busy()) {
        return;
    }
    m_pageSource = std::make_unique<MockPageSource>();
    const PageSourceResult result = readCurrentPage();
    m_errorDetail.clear();
    m_pageCaptureStatus = result.message;
    emit pageSourceChanged();
    setState(State::Ready);
}

void AppController::useDevicePageSource()
{
    if (busy()) {
        return;
    }
    if (!sidecarSession()) {
        m_errorDetail = QStringLiteral("Der Seitencheck ist nur über den Start der Begleitapp verfügbar.");
        setState(State::Error);
        return;
    }
    const QString configuredRoot = qEnvironmentVariable("KI_NOTEBOOK_XOCHITL_ROOT");
    m_pageSource = std::make_unique<DevicePageSource>(configuredRoot);
    const PageSourceResult result = readCurrentPage();
    if (!result.ok) {
        m_errorDetail = result.message;
        setState(State::Error);
        return;
    }

    m_errorDetail.clear();
    setState(State::Ready);
}

PageSourceResult AppController::readCurrentPage()
{
    if (!m_pageSource) {
        return PageSourceResult{
            false,
            {},
            QStringLiteral("page_source_missing"),
            QStringLiteral("Keine Seitendatenquelle ist konfiguriert.")};
    }

    const PageSourceResult result = m_pageSource->readCurrentPage();
    m_currentPage = result.ok ? result.snapshot : PageSnapshot{};
    m_pageCaptureStatus = result.message;
    emit pageChanged();
    emit pageSourceChanged();
    return result;
}

void AppController::setState(State state)
{
    if (m_state == state) {
        if (state == State::Error) {
            emit statusTextChanged();
        }
        return;
    }
    const bool wasBusy = busy();
    const bool hadAnswer = hasAnswer();
    m_state = state;
    if (!hasAnswer()) {
        m_answerTitle.clear();
        m_answerMarkdown.clear();
        m_confidence.clear();
    }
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
    case State::Empty: return QStringLiteral("empty");
    case State::Aborted: return QStringLiteral("aborted");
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
    case State::Empty: return QStringLiteral("Keine Linien erkannt");
    case State::Aborted: return QStringLiteral("Abgebrochen");
    case State::Error: return QStringLiteral("Fehler");
    }
    return QStringLiteral("Fehler");
}

QString AppController::statusTextFor(State state)
{
    switch (state) {
    case State::Ready: return QStringLiteral("Bereit für eine lokale Vorschau.");
    case State::SelectPage: return QStringLiteral("Bestätige die Auswahl für die lokale Vorschau.");
    case State::Processing: return QStringLiteral("Das lokale Mock-Ergebnis wird geladen.");
    case State::AnswerBelow: return QStringLiteral("Das lokale Mock-Ergebnis ist verfügbar.");
    case State::Continuation: return QStringLiteral("Das Mock-Ergebnis erscheint auf der Vorschau-Fortsetzungsseite.");
    case State::Empty: return QStringLiteral("Der Parser hat keine unterstützten Linien gefunden.");
    case State::Aborted: return QStringLiteral("Starte die Vorschau bei Bedarf erneut.");
    case State::Error: return QStringLiteral("Fehler. Bitte Auswahl prüfen und erneut versuchen.");
    }
    return QStringLiteral("Unbekannter Zustand.");
}

void AppController::applyOfflineResult(const QByteArray &json)
{
    const QJsonObject result = QJsonDocument::fromJson(json).object();
    const QString status = result.value(QStringLiteral("status")).toString();
    const bool ok = result.value(QStringLiteral("ok")).toBool();
    const QJsonObject answer = result.value(QStringLiteral("backend_response")).toObject();
    const bool isMock = answer.value(QStringLiteral("mode")).toString() == QStringLiteral("mock");
    if (ok && isMock && status == QStringLiteral("no_supported_lines")) {
        setState(State::Empty);
        return;
    }
    if (!ok && status == QStringLiteral("simulated_timeout")) {
        m_errorDetail = QStringLiteral("Zeitüberschreitung im lokalen Demo-Backend. Bitte erneut versuchen.");
        setState(State::Error);
        return;
    }
    const QString title = answer.value(QStringLiteral("title")).toString();
    const QString body = answer.value(QStringLiteral("answer_markdown")).toString();
    const QString layout = answer.value(QStringLiteral("layout_hint")).toString();
    const bool continuation = layout == QStringLiteral("continuation");
    if (!ok || !isMock || status != QStringLiteral("mock_response_ready")
        || title.trimmed().isEmpty() || body.trimmed().isEmpty()
        || (layout != QStringLiteral("append_below") && layout != QStringLiteral("side") && !continuation)
        || (continuation && !answer.value(QStringLiteral("continuation_allowed")).toBool())) {
        m_errorDetail = QStringLiteral("Das lokale Demo-Ergebnis hat ein ungültiges Format.");
        setState(State::Error);
        return;
    }

    m_answerTitle = title;
    m_answerMarkdown = body;
    m_confidence = answer.value(QStringLiteral("confidence")).toString();
    const QString layoutMode = layout == QStringLiteral("append_below") ? QStringLiteral("below") : layout;
    if (m_layoutMode != layoutMode) {
        m_layoutMode = layoutMode;
        emit layoutModeChanged();
    }
    const bool hadAnswer = hasAnswer();
    setState(continuation ? State::Continuation : State::AnswerBelow);
    if (hadAnswer) {
        emit answerChanged();
    }
}

} // namespace remarkable
