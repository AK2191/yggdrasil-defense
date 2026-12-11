#include "PageSource.h"

#include <QDir>
#include <QDirIterator>
#include <QFileInfo>
#include <QDateTime>

namespace remarkable {

QString MockPageSource::mode() const
{
    return QStringLiteral("mock");
}

PageSourceResult MockPageSource::readCurrentPage()
{
    PageSourceResult result;
    result.ok = true;
    result.snapshot.pageId = QStringLiteral("page-12");
    result.snapshot.title = QStringLiteral("Kundentermin");
    result.snapshot.contentType = QStringLiteral("image/png");
    result.snapshot.imageBase64 = QByteArrayLiteral(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=");
    result.snapshot.originalReadOnly = true;
    result.code = QStringLiteral("mock_page_read");
    result.message = QStringLiteral("Synthetische Testseite gelesen; Original bleibt unverändert.");
    return result;
}

QString DevicePageSource::mode() const
{
    return QStringLiteral("device");
}

DevicePageSource::DevicePageSource(QString rootPath)
    : m_rootPath(rootPath.trimmed())
{
    if (m_rootPath.isEmpty()) {
        m_rootPath = defaultRootPath();
    }
    m_rootPath = QDir::cleanPath(m_rootPath);
}

QString DevicePageSource::rootPath() const
{
    return m_rootPath;
}

QString DevicePageSource::defaultRootPath()
{
    return QStringLiteral("/home/root/.local/share/remarkable/xochitl");
}

PageSourceResult DevicePageSource::readCurrentPage()
{
    PageSourceResult result;
    const QDir root(m_rootPath);
    if (!root.exists()) {
        result.code = QStringLiteral("device_root_missing");
        result.message = QStringLiteral("Der konfigurierte Xochitl-Root fehlt: %1").arg(m_rootPath);
        return result;
    }

    QFileInfo newest;
    bool found = false;
    QDirIterator iterator(
        m_rootPath,
        QStringList() << QStringLiteral("*.rm"),
        QDir::Files | QDir::Readable,
        QDirIterator::Subdirectories);
    while (iterator.hasNext()) {
        iterator.next();
        const QFileInfo candidate = iterator.fileInfo();
        if (!candidate.isFile()) {
            continue;
        }
        if (!found
            || candidate.lastModified() > newest.lastModified()
            || (candidate.lastModified() == newest.lastModified()
                && candidate.absoluteFilePath() > newest.absoluteFilePath())) {
            newest = candidate;
            found = true;
        }
    }

    if (!found) {
        result.code = QStringLiteral("device_no_page_candidates");
        result.message = QStringLiteral("Im Xochitl-Root wurden keine .rm-Seitenkandidaten gefunden: %1")
                             .arg(m_rootPath);
        return result;
    }

    result.ok = true;
    result.code = QStringLiteral("device_page_candidate");
    result.snapshot.pageId = QStringLiteral("candidate:") + newest.fileName();
    result.snapshot.title = QStringLiteral("Newest page candidate");
    result.snapshot.contentType = QStringLiteral("application/x-remarkable-page");
    result.snapshot.sourcePath = newest.absoluteFilePath();
    result.snapshot.byteSize = newest.size();
    result.snapshot.modifiedAt = newest.lastModified().toString(Qt::ISODateWithMs);
    result.snapshot.selectionMethod = QStringLiteral("newest_page_candidate");
    result.snapshot.originalReadOnly = true;
    result.message = QStringLiteral(
        "Newest page candidate (Heuristik, nicht garantiert aktuell): %1 · %2 Bytes · geändert %3")
                         .arg(result.snapshot.sourcePath)
                         .arg(result.snapshot.byteSize)
                         .arg(result.snapshot.modifiedAt);
    return result;
}

} // namespace remarkable

