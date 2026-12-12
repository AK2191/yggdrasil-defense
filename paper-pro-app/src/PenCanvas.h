#pragma once

#include <QLineF>
#include <QQuickPaintedItem>
#include <QVector>

namespace remarkable {

class PenCanvas final : public QQuickPaintedItem
{
    Q_OBJECT
    Q_PROPERTY(bool tabletSeen READ tabletSeen NOTIFY tabletSeenChanged)
    Q_PROPERTY(int strokeCount READ strokeCount NOTIFY strokeCountChanged)
    Q_PROPERTY(bool inkFull READ inkFull NOTIFY inkFullChanged)

public:
    PenCanvas();
    void paint(QPainter *painter) override;
    bool tabletSeen() const { return m_tabletSeen; }
    int strokeCount() const { return m_strokeCount; }
    bool inkFull() const { return m_inkFull; }

    Q_INVOKABLE void attach(QQuickItem *surface);
    Q_INVOKABLE void clearInk();

signals:
    void tabletSeenChanged();
    void strokeCountChanged();
    void inkFullChanged();

protected:
    bool eventFilter(QObject *watched, QEvent *event) override;

private:
    void addMark(const QPointF &from, const QPointF &to);
    QVector<QLineF> m_marks;
    QPointF m_lastPoint;
    bool m_tabletSeen = false;
    bool m_capturing = false;
    bool m_insideStroke = false;
    bool m_inkFull = false;
    int m_strokeCount = 0;
};

} // namespace remarkable
