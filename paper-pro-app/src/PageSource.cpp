#include "PageSource.h"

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

PageSourceResult DevicePageSource::readCurrentPage()
{
    PageSourceResult result;
    result.code = QStringLiteral("device_page_source_unavailable");
    result.message = QStringLiteral(
        "Die Gerätequelle ist noch nicht implementiert. Xochitl-Seiten sind proprietär und "
        "der Zugriff auf die aktuell ausgewählte Seite ist nicht bestätigt.");
    return result;
}

} // namespace remarkable

