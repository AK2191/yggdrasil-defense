#include "PenCanvas.h"

#include <QCoreApplication>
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
    emit strokeCountChanged();
    if (m_inkFull) {
        m_inkFull = false;
        emit inkFullChanged();
    }
    update();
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
    if (!window() || watched != window() || !isVisible()) {
        return false;
    }
    const auto type = event->type();
    if (type == QEvent::WindowDeactivate) {
        m_capturing = false;
        m_insideStroke = false;
    }
    if (type != QEvent::TabletPress && type != QEvent::TabletMove && type != QEvent::TabletRelease) {
        return false;
    }
    if (!m_tabletSeen) {
        m_tabletSeen = true;
        emit tabletSeenChanged();
    }
    auto *tablet = static_cast<QTabletEvent *>(event);
    const QPointF point = mapFromScene(tablet->position());
    const bool inside = contains(point);
    if (type == QEvent::TabletPress) {
        m_capturing = inside && tablet->pointerType() != QPointingDevice::PointerType::Eraser
            && (tablet->button() == Qt::LeftButton || tablet->pressure() > 0);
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
