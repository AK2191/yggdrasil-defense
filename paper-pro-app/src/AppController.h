#pragma once

#include <QObject>
#include <QByteArray>
#include <QString>
#include <QtGlobal>

#include <memory>

#include "PageSource.h"

namespace remarkable {

class AppController final : public QObject
{
    Q_OBJECT
    Q_PROPERTY(QString workflowState READ workflowState NOTIFY workflowStateChanged)
    Q_PROPERTY(QString stateLabel READ stateLabel NOTIFY stateLabelChanged)
    Q_PROPERTY(QString statusText READ statusText NOTIFY statusTextChanged)
    Q_PROPERTY(QString pageId READ pageId NOTIFY pageChanged)
    Q_PROPERTY(QString pageTitle READ pageTitle NOTIFY pageChanged)
    Q_PROPERTY(QString pageSourceMode READ pageSourceMode NOTIFY pageSourceChanged)
    Q_PROPERTY(QString pageCaptureStatus READ pageCaptureStatus NOTIFY pageSourceChanged)
    Q_PROPERTY(bool sidecarSession READ sidecarSession CONSTANT)
    Q_PROPERTY(QString layoutMode READ layoutMode WRITE setLayoutMode NOTIFY layoutModeChanged)
    Q_PROPERTY(QString answerTitle READ answerTitle NOTIFY answerChanged)
    Q_PROPERTY(QString answerMarkdown READ answerMarkdown NOTIFY answerChanged)
    Q_PROPERTY(QString confidence READ confidence NOTIFY answerChanged)
    Q_PROPERTY(bool busy READ busy NOTIFY busyChanged)
    Q_PROPERTY(bool hasAnswer READ hasAnswer NOTIFY answerChanged)

public:
    explicit AppController(QObject *parent = nullptr);

    QString workflowState() const;
    QString stateLabel() const;
    QString statusText() const;
    QString pageId() const;
    QString pageTitle() const;
    QString pageSourceMode() const;
    QString pageCaptureStatus() const;
    bool sidecarSession() const;
    QString layoutMode() const;
    void setLayoutMode(const QString &mode);
    QString answerTitle() const;
    QString answerMarkdown() const;
    QString confidence() const;
    bool busy() const;
    bool hasAnswer() const;

    Q_INVOKABLE void generateAnswer();
    Q_INVOKABLE void confirmSelection();
    Q_INVOKABLE void simulateNoSpace();
    Q_INVOKABLE void simulateError();
    Q_INVOKABLE void simulateEmpty();
    Q_INVOKABLE void cancelProcessing();
    Q_INVOKABLE void discardAnswer();
    Q_INVOKABLE void reset();
    Q_INVOKABLE void useMockPageSource();
    Q_INVOKABLE void useDevicePageSource();

signals:
    void workflowStateChanged();
    void stateLabelChanged();
    void statusTextChanged();
    void pageChanged();
    void pageSourceChanged();
    void layoutModeChanged();
    void answerChanged();
    void busyChanged();

private:
    enum class State { Ready, SelectPage, Processing, AnswerBelow, Continuation, Empty, Aborted, Error };

    void setState(State state);
    static QString stateName(State state);
    static QString stateLabelFor(State state);
    static QString statusTextFor(State state);
    void applyOfflineResult(const QByteArray &json);
    PageSourceResult readCurrentPage();

    State m_state = State::Ready;
    QString m_layoutMode = QStringLiteral("below");
    QString m_answerTitle;
    QString m_answerMarkdown;
    QString m_confidence;
    quint64 m_requestGeneration = 0;
    std::unique_ptr<PageSource> m_pageSource;
    PageSnapshot m_currentPage;
    QString m_pageCaptureStatus;
    QString m_errorDetail;
    const bool m_sidecarSession;
};

} // namespace remarkable
