#pragma once

#include <QByteArray>
#include <QString>

namespace remarkable {

struct PageSnapshot
{
    QString pageId;
    QString title;
    QString contentType;
    QByteArray imageBase64;
    QString sourcePath;
    qint64 byteSize = 0;
    QString modifiedAt;
    QString selectionMethod;
    bool originalReadOnly = true;
};

struct PageSourceResult
{
    bool ok = false;
    PageSnapshot snapshot;
    QString code;
    QString message;
};

class PageSource
{
public:
    virtual ~PageSource() = default;
    virtual QString mode() const = 0;
    virtual PageSourceResult readCurrentPage() = 0;
};

class MockPageSource final : public PageSource
{
public:
    QString mode() const override;
    PageSourceResult readCurrentPage() override;
};

class DevicePageSource final : public PageSource
{
public:
    explicit DevicePageSource(QString rootPath = {});

    QString mode() const override;
    PageSourceResult readCurrentPage() override;

    QString rootPath() const;
    static QString defaultRootPath();

private:
    QString m_rootPath;
};

} // namespace remarkable

