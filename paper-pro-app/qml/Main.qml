import QtQuick 2.15
import QtQuick.Window 2.15

Window {
    id: root
    width: Screen.width
    height: Screen.height
    visible: true
    visibility: Window.FullScreen
    color: "#f4f3ef"
    title: "KI-Notizbuch · lokaler App-Prototyp"

    property color ink: "#20211f"
    property color inkSoft: "#62655e"
    property color inkFaint: "#96988f"
    property color line: "#d6d5ce"
    property color surface: "#fbfaf6"
    property color green: "#788675"

    ListModel {
        id: layoutModel

        ListElement {
            label: "Darunter"
            mode: "below"
        }
        ListElement {
            label: "Rechts daneben"
            mode: "side"
        }
        ListElement {
            label: "Fortsetzungsseite"
            mode: "continuation"
        }
    }

    function chooseLayout(mode) {
        appController.layoutMode = mode
    }

    Rectangle {
        anchors.fill: parent
        color: root.color

        Column {
            anchors.fill: parent
            anchors.margins: 28
            spacing: 18

            Row {
                width: parent.width
                height: 45
                spacing: 12

                Rectangle {
                    width: 35
                    height: 35
                    radius: 18
                    color: "transparent"
                    border.color: root.ink
                    border.width: 1

                    Text {
                        anchors.centerIn: parent
                        text: "rM"
                        color: root.ink
                        font.pixelSize: 11
                    }
                }

                Column {
                    spacing: 1

                    Text {
                        text: "reMarkable Paper Pro"
                        color: root.inkFaint
                        font.pixelSize: 10
                        font.bold: true
                        font.letterSpacing: 1.5
                    }

                    Text {
                        text: "KI-Notizbuch"
                        color: root.ink
                        font.pixelSize: 17
                        font.bold: true
                    }
                }

                Item {
                    width: Math.max(0, parent.width - 380)
                    height: 1
                }

                Rectangle {
                    width: 105
                    height: 28
                    radius: 15
                    color: surface
                    border.color: line

                    Text {
                        anchors.centerIn: parent
                        text: "●  MOCK"
                        color: green
                        font.pixelSize: 10
                        font.bold: true
                    }
                }

                Rectangle {
                    width: 112
                    height: 28
                    radius: 15
                    color: "transparent"
                    border.color: line

                    Text {
                        anchors.centerIn: parent
                        text: "Kein Netzwerk"
                        color: inkFaint
                        font.pixelSize: 10
                    }
                }
            }

            Rectangle {
                width: parent.width
                height: 46
                radius: 8
                color: surface
                border.color: line

                Row {
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 12

                    Text {
                        text: "●  " + appController.stateLabel.toUpperCase()
                        color: green
                        font.pixelSize: 10
                        font.bold: true
                        verticalAlignment: Text.AlignVCenter
                    }

                    Text {
                        text: appController.statusText
                        color: inkSoft
                        font.pixelSize: 11
                        verticalAlignment: Text.AlignVCenter
                        elide: Text.ElideRight
                        width: parent.width - 200
                    }

                    Text {
                        text: "MOCK · noch nicht verbunden"
                        color: inkFaint
                        font.pixelSize: 9
                        verticalAlignment: Text.AlignVCenter
                    }
                }
            }

            Row {
                width: parent.width
                height: parent.height - 155
                spacing: 0

                Rectangle {
                    width: 145
                    height: parent.height
                    color: "#eeede8"
                    border.color: line

                    Column {
                        anchors.fill: parent
                        anchors.margins: 14
                        spacing: 9

                        Text {
                            text: "MEIN NOTIZBUCH"
                            color: inkFaint
                            font.pixelSize: 9
                            font.bold: true
                            font.letterSpacing: 1
                        }

                        Repeater {
                            model: ["10 · Ideen", "11 · Recherche", "12 · Kundentermin", "13 · Antwort", "14 · Notizen"]

                            Rectangle {
                                width: parent.width
                                height: 55
                                radius: 6
                                color: index === 2 ? surface : "#e8e7e1"
                                border.color: index === 2 ? inkSoft : "#deddd7"

                                Text {
                                    anchors.left: parent.left
                                    anchors.leftMargin: 9
                                    anchors.top: parent.top
                                    anchors.topMargin: 8
                                    text: modelData.split(" · ")[0]
                                    color: ink
                                    font.pixelSize: 13
                                    font.bold: true
                                }

                                Text {
                                    anchors.left: parent.left
                                    anchors.leftMargin: 9
                                    anchors.bottom: parent.bottom
                                    anchors.bottomMargin: 8
                                    text: modelData.split(" · ")[1]
                                    color: inkFaint
                                    font.pixelSize: 9
                                }
                            }
                        }

                        Item {
                            height: 1
                            width: 1
                        }

                        Text {
                            text: "⌁  Originalseite geschützt"
                            color: inkFaint
                            font.pixelSize: 10
                            wrapMode: Text.WordWrap
                            width: parent.width
                        }
                    }
                }

                Rectangle {
                    width: parent.width - 395
                    height: parent.height
                    color: "#e1e0da"
                    border.color: line

                    Column {
                        anchors.fill: parent
                        anchors.margins: 18
                        spacing: 12

                        Row {
                            width: parent.width
                            height: 34

                            Column {
                                spacing: 2

                                Text {
                                    text: "AKTUELLE SEITE"
                                    color: inkFaint
                                    font.pixelSize: 9
                                    font.bold: true
                                    font.letterSpacing: 1.2
                                }

                                Text {
                                    text: appController.pageId + " · " + appController.pageTitle
                                    color: ink
                                    font.pixelSize: 16
                                    font.bold: true
                                }
                            }

                            Item {
                                width: parent.width - 250
                                height: 1
                            }

                            Rectangle {
                                width: 135
                                height: 32
                                radius: 7
                                color: ink

                                Text {
                                    anchors.centerIn: parent
                                    text: appController.busy ? "Wird verarbeitet …" : "✦  Antwort erzeugen"
                                    color: "#f4f3ef"
                                    font.pixelSize: 11
                                    font.bold: true
                                }

                                MouseArea {
                                    anchors.fill: parent
                                    enabled: !appController.busy
                                    onClicked: appController.workflowState === "select_page" ? appController.confirmSelection() : appController.generateAnswer()
                                }
                            }
                        }

                        Rectangle {
                            width: parent.width
                            height: parent.height - 74
                            color: surface
                            border.color: "#deddd7"

                            Component {
                                id: answerComponent

                                Column {
                                    width: parent.width - 50
                                    spacing: 7

                                    Text {
                                        text: "✦  KI-ANTWORT · MOCK"
                                        color: green
                                        font.pixelSize: 10
                                        font.bold: true
                                        font.letterSpacing: 1.1
                                    }

                                    Text {
                                        text: appController.answerTitle
                                        color: ink
                                        font.pixelSize: 15
                                        font.bold: true
                                    }

                                    Text {
                                        text: appController.answerMarkdown
                                        color: inkSoft
                                        font.pixelSize: 11
                                        lineHeight: 1.35
                                        wrapMode: Text.WordWrap
                                        width: parent.width
                                    }

                                    Text {
                                        text: "Antwort zu Seite 12 · keine echte API-Anfrage"
                                        color: inkFaint
                                        font.pixelSize: 9
                                    }
                                }
                            }

                            Row {
                                anchors.fill: parent
                                visible: appController.hasAnswer && (appController.workflowState === "continuation" || appController.layoutMode === "side")

                                Rectangle {
                                    width: parent.width / 2
                                    height: parent.height
                                    color: "transparent"

                                    Text {
                                        anchors.top: parent.top
                                        anchors.topMargin: 25
                                        anchors.left: parent.left
                                        anchors.leftMargin: 30
                                        text: "SEITE 12 · ORIGINAL"
                                        color: inkFaint
                                        font.pixelSize: 9
                                        font.bold: true
                                        font.letterSpacing: 1
                                    }

                                    Text {
                                        anchors.top: parent.top
                                        anchors.topMargin: 88
                                        anchors.left: parent.left
                                        anchors.leftMargin: 38
                                        width: parent.width - 65
                                        text: "Was sollte ich vor dem Kundentermin morgen vorbereiten?\n\n— kurze Checkliste für morgen"
                                        color: ink
                                        font.pixelSize: 17
                                        font.italic: true
                                        lineHeight: 1.45
                                        wrapMode: Text.WordWrap
                                    }
                                }

                                Rectangle {
                                    width: parent.width / 2
                                    height: parent.height
                                    color: appController.workflowState === "continuation" ? "#f0efea" : "transparent"
                                    border.color: line
                                    border.width: 1

                                    Text {
                                        anchors.top: parent.top
                                        anchors.topMargin: 25
                                        anchors.left: parent.left
                                        anchors.leftMargin: 25
                                        text: appController.workflowState === "continuation" ? "SEITE 13 · FORTSETZUNG" : "KI-ANTWORT · RECHTS"
                                        color: inkFaint
                                        font.pixelSize: 9
                                        font.bold: true
                                        font.letterSpacing: 1
                                    }

                                    Loader {
                                        anchors.left: parent.left
                                        anchors.leftMargin: 25
                                        anchors.right: parent.right
                                        anchors.rightMargin: 20
                                        anchors.top: parent.top
                                        anchors.topMargin: 82
                                        sourceComponent: answerComponent
                                    }

                                    Text {
                                        visible: appController.workflowState === "continuation"
                                        anchors.bottom: parent.bottom
                                        anchors.bottomMargin: 20
                                        anchors.left: parent.left
                                        anchors.leftMargin: 20
                                        text: "↳ Kein Platz auf Seite 12 · Original bleibt unverändert"
                                        color: green
                                        font.pixelSize: 9
                                    }
                                }
                            }

                            Column {
                                anchors.fill: parent
                                anchors.margins: 30
                                spacing: 0
                                visible: !appController.hasAnswer || (appController.workflowState !== "continuation" && appController.layoutMode !== "side")

                                Text {
                                    text: "SEITE 12 · ORIGINAL"
                                    color: inkFaint
                                    font.pixelSize: 9
                                    font.bold: true
                                    font.letterSpacing: 1
                                }

                                Text {
                                    text: "Was sollte ich vor dem Kundentermin morgen vorbereiten?\n\n— kurze Checkliste für morgen"
                                    color: ink
                                    font.pixelSize: 18
                                    font.italic: true
                                    lineHeight: 1.45
                                    wrapMode: Text.WordWrap
                                    width: parent.width - 20
                                    height: appController.hasAnswer ? 150 : 260
                                }

                                Rectangle {
                                    width: parent.width - 20
                                    height: 1
                                    color: "#b5beb0"
                                    visible: appController.hasAnswer
                                }

                                Loader {
                                    width: parent.width - 20
                                    sourceComponent: answerComponent
                                    visible: appController.hasAnswer
                                }
                            }

                            Rectangle {
                                anchors.centerIn: parent
                                width: 280
                                height: 140
                                radius: 8
                                color: "#fbfaf6"
                                border.color: line
                                visible: appController.workflowState === "processing" || appController.workflowState === "select_page" || appController.workflowState === "error"

                                Column {
                                    anchors.centerIn: parent
                                    spacing: 10

                                    Text {
                                        anchors.horizontalCenter: parent.horizontalCenter
                                        text: appController.workflowState === "processing" ? "Wird verarbeitet …" : (appController.workflowState === "error" ? "Mock-Fehler" : "Seite 12 senden?")
                                        color: ink
                                        font.pixelSize: 14
                                        font.bold: true
                                    }

                                    Text {
                                        anchors.horizontalCenter: parent.horizontalCenter
                                        text: appController.workflowState === "processing" ? "Lokaler Mock · keine Datenübertragung" : (appController.workflowState === "error" ? "Backend nicht erreichbar · keine Daten geändert" : "Die Originalnotiz bleibt geschützt.")
                                        color: inkSoft
                                        font.pixelSize: 10
                                    }

                                    Rectangle {
                                        visible: appController.workflowState === "select_page" || appController.workflowState === "error"
                                        width: 150
                                        height: 28
                                        anchors.horizontalCenter: parent.horizontalCenter
                                        radius: 5
                                        color: ink

                                        Text {
                                            anchors.centerIn: parent
                                            text: appController.workflowState === "error" ? "Erneut versuchen" : "Verarbeitung starten"
                                            color: "#f4f3ef"
                                            font.pixelSize: 10
                                            font.bold: true
                                        }

                                        MouseArea {
                                            anchors.fill: parent
                                            onClicked: appController.workflowState === "error" ? appController.generateAnswer() : appController.confirmSelection()
                                        }
                                    }
                                }
                            }
                        }

                        Text {
                            text: "12 / 16        ·  Paper-Pro-Ansicht (simuliert)"
                            color: inkFaint
                            font.pixelSize: 9
                            font.letterSpacing: 1
                        }
                    }
                }

                Rectangle {
                    width: 250
                    height: parent.height
                    color: "#eeede8"
                    border.color: line

                    Column {
                        anchors.fill: parent
                        anchors.margins: 18
                        spacing: 13

                        Text {
                            text: "MOCK-STEUERUNG"
                            color: inkFaint
                            font.pixelSize: 9
                            font.bold: true
                            font.letterSpacing: 1.2
                        }

                        Text {
                            text: "Antwortposition"
                            color: ink
                            font.pixelSize: 13
                            font.bold: true
                        }

                        Repeater {
                            model: layoutModel

                            Rectangle {
                                width: parent.width
                                height: 32
                                radius: 6
                                color: appController.layoutMode === mode ? surface : "transparent"
                                border.color: line

                                Text {
                                    anchors.left: parent.left
                                    anchors.leftMargin: 10
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: label
                                    color: inkSoft
                                    font.pixelSize: 11
                                }

                                MouseArea {
                                    anchors.fill: parent
                                    onClicked: root.chooseLayout(mode)
                                }
                            }
                        }

                        Rectangle {
                            width: parent.width
                            height: 1
                            color: line
                        }

                        Text {
                            text: "Testaktionen"
                            color: ink
                            font.pixelSize: 13
                            font.bold: true
                        }

                        Rectangle {
                            width: parent.width
                            height: 32
                            radius: 6
                            color: "transparent"
                            border.color: line

                            Text {
                                anchors.centerIn: parent
                                text: "Gerätequelle prüfen"
                                color: inkSoft
                                font.pixelSize: 10
                            }

                            MouseArea {
                                anchors.fill: parent
                                onClicked: appController.useDevicePageSource()
                            }
                        }

                        Rectangle {
                            width: parent.width
                            height: 32
                            radius: 6
                            color: surface
                            border.color: line

                            Text {
                                anchors.centerIn: parent
                                text: "Mock-Quelle verwenden"
                                color: inkSoft
                                font.pixelSize: 10
                            }

                            MouseArea {
                                anchors.fill: parent
                                onClicked: appController.useMockPageSource()
                            }
                        }

                        Rectangle {
                            width: parent.width
                            height: 32
                            radius: 6
                            color: surface
                            border.color: line

                            Text {
                                anchors.centerIn: parent
                                text: "Kein Platz simulieren"
                                color: inkSoft
                                font.pixelSize: 10
                            }

                            MouseArea {
                                anchors.fill: parent
                                onClicked: appController.simulateNoSpace()
                            }
                        }

                        Rectangle {
                            width: parent.width
                            height: 32
                            radius: 6
                            color: "transparent"
                            border.color: line

                            Text {
                                anchors.centerIn: parent
                                text: "Fehler simulieren"
                                color: inkSoft
                                font.pixelSize: 10
                            }

                            MouseArea {
                                anchors.fill: parent
                                onClicked: appController.simulateError()
                            }
                        }

                        Rectangle {
                            width: parent.width
                            height: 32
                            radius: 6
                            color: "transparent"
                            border.color: line

                            Text {
                                anchors.centerIn: parent
                                text: "Antwort verwerfen"
                                color: inkSoft
                                font.pixelSize: 10
                            }

                            MouseArea {
                                anchors.fill: parent
                                onClicked: appController.discardAnswer()
                            }
                        }

                        Rectangle {
                            width: parent.width
                            height: 32
                            radius: 6
                            color: "transparent"
                            border.color: line

                            Text {
                                anchors.centerIn: parent
                                text: "↺ Zurücksetzen"
                                color: inkSoft
                                font.pixelSize: 10
                            }

                            MouseArea {
                                anchors.fill: parent
                                onClicked: appController.reset()
                            }
                        }

                        Item {
                            width: 1
                            height: 1
                        }

                        Text {
                            text: "API-SCHLÜSSEL"
                            color: inkFaint
                            font.pixelSize: 9
                            font.bold: true
                            font.letterSpacing: 1
                        }

                        Text {
                            text: "SEITENQUELLE: " + appController.pageSourceMode.toUpperCase()
                            color: inkFaint
                            font.pixelSize: 9
                            font.bold: true
                            font.letterSpacing: 1
                        }

                        Text {
                            text: appController.pageCaptureStatus
                            color: inkFaint
                            font.pixelSize: 9
                            wrapMode: Text.WordWrap
                            width: parent.width
                        }

                        Text {
                            text: "bleibt ausschließlich im Backend"
                            color: inkSoft
                            font.pixelSize: 10
                            wrapMode: Text.WordWrap
                            width: parent.width
                        }

                        Text {
                            text: "Diese App sendet im Stage-A-Prototyp keine Daten."
                            color: inkFaint
                            font.pixelSize: 10
                            wrapMode: Text.WordWrap
                            width: parent.width
                        }
                    }
                }
            }
        }
    }
}

