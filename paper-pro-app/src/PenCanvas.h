#pragma once

#include <QLineF>
#include <QQuickPaintedItem>
#include <QVector>

namespace remarkable {

class PenCanvas final : public QQuickPaintedItem
{
    Q_OBJECT
    Q_PROPERTY(QString tabletStatusText READ tabletStatusText NOTIFY tabletStatusChanged)
    Q_PROPERTY(int strokeCount READ strokeCount NOTIFY strokeCountChanged)
    Q_PROPERTY(bool inkFull READ inkFull NOTIFY inkFullChanged)

public:
    enum class TabletStatus { NoEvent, Proximity, Outside, Inside };

    PenCanvas();
    void paint(QPainter *painter) override;
    TabletStatus tabletStatus() const { return m_tabletStatus; }
    QString tabletStatusText() const;
    int strokeCount() const { return m_strokeCount; }
    bool inkFull() const { return m_inkFull; }

    Q_INVOKABLE void attach(QQuickItem *surface);
    Q_INVOKABLE void clearInk();

signals:
    void tabletStatusChanged();
    void strokeCountChanged();
    void inkFullChanged();

protected:
    bool eventFilter(QObject *watched, QEvent *event) override;

private:
    void setTabletStatus(TabletStatus status);
    void addMark(const QPointF &from, const QPointF &to);
    QVector<QLineF> m_marks;
    QPointF m_lastPoint;
    TabletStatus m_tabletStatus = TabletStatus::NoEvent;
    bool m_capturing = false;
    bool m_insideStroke = false;
    bool m_inkFull = false;
    int m_strokeCount = 0;
};

} // namespace remarkable
