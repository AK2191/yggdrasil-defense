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
            buttonLabel: "Darunter"
            mode: "below"
        }
        ListElement {
            buttonLabel: "Rechts daneben"
            mode: "side"
        }
        ListElement {
            buttonLabel: "Fortsetzungsseite"
            mode: "continuation"
        }
    }

    property string lastInput: ""
    property bool penMode: startPenTest
    readonly property bool mockIdle: !appController.busy && appController.pageSourceMode === "mock"

    component ActionButton: Rectangle {
        id: control
        property string label
        property bool emphasized: false
        property bool selected: false
        signal activated()

        height: 48
        radius: 6
        color: tap.pressed || emphasized ? root.ink : root.surface
        border.color: selected ? root.ink : root.line
        border.width: selected ? 2 : 1
        opacity: enabled ? 1 : 0.45

        Text {
            anchors.fill: parent
            anchors.margins: 5
            text: control.label
            textFormat: Text.PlainText
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            wrapMode: Text.Wrap
            color: tap.pressed || control.emphasized ? root.surface : root.ink
            font.pixelSize: 13
        }

        TapHandler {
            id: tap
            gesturePolicy: TapHandler.DragThreshold
            onTapped: {
                root.lastInput = control.label
                control.activated()
            }
        }
    }

    function requestPreview() {
        if (appController.workflowState === "select_page")
            appController.confirmSelection()
        else
            appController.generateAnswer()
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
                height: 62
                radius: 8
                color: surface
                border.color: line

                Column {
                    anchors.fill: parent
                    anchors.margins: 10
                    spacing: 4

                    Text {
                        width: parent.width
                        text: appController.stateLabel + " · " + appController.statusText
                        color: ink
                        font.pixelSize: 13
                        textFormat: Text.PlainText
                        elide: Text.ElideRight
                    }

                    Text {
                        width: parent.width
                        text: root.lastInput ? "Letzte Eingabe: " + root.lastInput : "Tippe auf eine Aktion."
                        color: inkSoft
                        font.pixelSize: 12
                        textFormat: Text.PlainText
                        elide: Text.ElideRight
                    }
                }
            }

            Row {
                width: parent.width
                height: parent.height - 45 - 62 - 2 * parent.spacing
                spacing: 0

                Rectangle {
                    id: notebookRail
                    width: parent.width >= 850 ? 145 : 0
                    visible: width > 0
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
                    width: parent.width - notebookRail.width - controlsPanel.width
                    height: parent.height
                    color: "#e1e0da"
                    border.color: line

                    Column {
                        anchors.fill: parent
                        anchors.margins: 18
                        spacing: 12

                        Row {
                            width: parent.width
                            height: 48
                            spacing: 8

                            Column {
                                width: parent.width - previewButton.width - parent.spacing
                                spacing: 2

                                Text {
                                    text: root.penMode ? "EINGABEDIAGNOSE" :
                                          appController.pageSourceMode === "mock" ? "BEISPIELNOTIZ" : "SEITENCHECK · NUR METADATEN"
                                    color: inkFaint
                                    font.pixelSize: 9
                                    font.bold: true
                                    font.letterSpacing: 1.2
                                }

                                Text {
                                    text: root.penMode ? "Stiftfläche" : appController.pageSourceMode === "mock" ?
                                          appController.pageId + " · " + appController.pageTitle :
                                          appController.pageTitle
                                    width: parent.width
                                    elide: Text.ElideRight
                                    color: ink
                                    font.pixelSize: 16
                                    font.bold: true
                                }
                            }

                            ActionButton {
                                id: previewButton
                                objectName: "previewButton"
                                width: 145
                                label: root.penMode ? "Stiftfläche leeren" :
                                       appController.busy ? "Wird verarbeitet …" :
                                       appController.workflowState === "select_page" ? "Auswahl bestätigen" : "Antwort erzeugen"
                                emphasized: true
                                enabled: root.penMode || !appController.busy
                                onActivated: {
                                    if (root.penMode)
                                        penCanvas.clearInk()
                                    else
                                        root.requestPreview()
                                }
                            }
                        }

                        Rectangle {
                            width: parent.width
                            height: parent.height - previewButton.height - pageActions.height - 2 * parent.spacing
                            color: surface
                            border.color: "#deddd7"

                            Component {
                                id: answerComponent

                                Column {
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
                                        textFormat: Text.PlainText
                                        width: parent.width
                                        wrapMode: Text.Wrap
                                        color: ink
                                        font.pixelSize: 15
                                        font.bold: true
                                    }

                                    Text {
                                        text: appController.answerMarkdown
                                        textFormat: Text.PlainText
                                        color: inkSoft
                                        font.pixelSize: 11
                                        lineHeight: 1.35
                                        wrapMode: Text.WordWrap
                                        width: parent.width
                                    }

                                    Text {
                                        text: "Demo-Ergebnis aus einer öffentlichen Testseite"
                                        color: inkFaint
                                        font.pixelSize: 9
                                        width: parent.width
                                        wrapMode: Text.WordWrap
                                    }
                                }
                            }

                            Row {
                                anchors.fill: parent
                                visible: !root.penMode && appController.hasAnswer && (appController.workflowState === "continuation" || appController.layoutMode === "side")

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
                                        text: "↳ Vorschau zu Seite 12"
                                        color: green
                                        font.pixelSize: 9
                                    }
                                }
                            }

                            Column {
                                anchors.fill: parent
                                anchors.margins: 30
                                spacing: 0
                                visible: !root.penMode && appController.pageSourceMode === "mock" &&
                                         (!appController.hasAnswer || (appController.workflowState !== "continuation" && appController.layoutMode !== "side"))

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
                                width: Math.min(280, parent.width - 12)
                                height: dialogContent.implicitHeight + 32
                                radius: 8
                                color: "#fbfaf6"
                                border.color: line
                                visible: !root.penMode && ["processing", "select_page", "error", "empty", "aborted"].indexOf(appController.workflowState) >= 0

                                Column {
                                    id: dialogContent
                                    anchors.centerIn: parent
                                    width: parent.width - 24
                                    spacing: 10

                                    Text {
                                        width: parent.width
                                        horizontalAlignment: Text.AlignHCenter
                                        text: appController.stateLabel
                                        color: ink
                                        font.pixelSize: 14
                                        font.bold: true
                                    }

                                    Text {
                                        width: parent.width
                                        horizontalAlignment: Text.AlignHCenter
                                        text: appController.statusText
                                        textFormat: Text.PlainText
                                        wrapMode: Text.Wrap
                                        color: inkSoft
                                        font.pixelSize: 10
                                    }

                                    ActionButton {
                                        objectName: "confirmButton"
                                        visible: !appController.busy
                                        width: Math.min(170, parent.width)
                                        anchors.horizontalCenter: parent.horizontalCenter
                                        label: appController.workflowState === "select_page" ? "Vorschau starten" : "Erneut versuchen"
                                        emphasized: true
                                        onActivated: root.requestPreview()
                                    }

                                    ActionButton {
                                        objectName: "cancelButton"
                                        visible: appController.busy || appController.workflowState === "select_page"
                                        width: Math.min(170, parent.width)
                                        anchors.horizontalCenter: parent.horizontalCenter
                                        label: "Abbrechen"
                                        onActivated: appController.cancelProcessing()
                                    }
                                }
                            }

                            Column {
                                anchors.fill: parent
                                anchors.margins: 12
                                spacing: 8
                                visible: root.penMode

                                Text {
                                    id: penTitle
                                    width: parent.width
                                    text: "Stifttest · nur Arbeitsspeicher"
                                    font.bold: true
                                    font.pixelSize: 15
                                    color: ink
                                }

                                Text {
                                    id: penStatus
                                    width: parent.width
                                    wrapMode: Text.Wrap
                                    text: penCanvas.inkFull ? "Stiftfläche voll. Bitte leeren." :
                                          penCanvas.tabletSeen ? "Qt-Stift erkannt · Striche: " + penCanvas.strokeCount :
                                          "Warte auf Qt-Stiftereignis. Ziehe mit der Stiftspitze eine kurze Linie."
                                    font.pixelSize: 13
                                    color: ink
                                }

                                Rectangle {
                                    id: inkSurface
                                    objectName: "inkSurface"
                                    width: parent.width
                                    height: Math.max(0, parent.height - penTitle.height - penStatus.height - 2 * parent.spacing)
                                    color: "#ffffff"
                                    border.color: line
                                    clip: true
                                    Component.onCompleted: penCanvas.attach(inkSurface)
                                }
                            }
                        }

                        Row {
                            id: pageActions
                            width: parent.width
                            height: 48
                            spacing: 8

                            ActionButton {
                                objectName: "returnButton"
                                width: Math.min(170, (parent.width - parent.spacing) / 2)
                                label: appController.sidecarSession ? "Zurück zu Xochitl" : "Demo schließen"
                                onActivated: Qt.quit()
                            }

                            ActionButton {
                                objectName: "penTestButton"
                                width: Math.min(145, (parent.width - parent.spacing) / 2)
                                label: root.penMode ? "Zurück zur Demo" : "Stifttest öffnen"
                                onActivated: root.penMode = !root.penMode
                            }
                        }
                    }
                }

                Rectangle {
                    id: controlsPanel
                    width: Math.min(250, Math.max(175, parent.width * 0.31))
                    height: parent.height
                    color: "#eeede8"
                    border.color: line

                    Flickable {
                        id: toolsViewport
                        objectName: "toolsViewport"
                        anchors.fill: parent
                        anchors.margins: 12
                        anchors.topMargin: 34
                        clip: true
                        contentWidth: width
                        contentHeight: sideControls.implicitHeight
                        flickableDirection: Flickable.VerticalFlick
                        boundsBehavior: Flickable.StopAtBounds

                        Column {
                            id: sideControls
                            width: toolsViewport.width
                            spacing: 7

                            Text {
                                text: "Antwortposition"
                                color: ink
                                font.pixelSize: 13
                                font.bold: true
                            }

                            Repeater {
                                model: layoutModel

                                ActionButton {
                                    required property string mode
                                    required property string buttonLabel
                                    objectName: "layout-" + mode
                                    width: parent.width
                                    label: buttonLabel
                                    selected: appController.layoutMode === mode
                                    enabled: !appController.busy
                                    onActivated: appController.layoutMode = mode
                                }
                            }

                            Text {
                                text: "Testaktionen"
                                color: ink
                                font.pixelSize: 13
                                font.bold: true
                            }

                            ActionButton {
                                objectName: "scanButton"
                                width: parent.width
                                label: appController.sidecarSession ? ".rm-Metadaten prüfen" : "Seitenscan über Begleitapp"
                                enabled: appController.sidecarSession && !appController.busy
                                onActivated: appController.useDevicePageSource()
                            }

                            ActionButton {
                                objectName: "mockButton"
                                width: parent.width
                                label: "Mock-Quelle verwenden"
                                enabled: !appController.busy
                                onActivated: appController.useMockPageSource()
                            }

                            ActionButton {
                                objectName: "noSpaceButton"
                                width: parent.width
                                label: "Kein Platz simulieren"
                                enabled: root.mockIdle
                                onActivated: appController.simulateNoSpace()
                            }

                            ActionButton {
                                objectName: "errorButton"
                                width: parent.width
                                label: "Fehler simulieren"
                                enabled: root.mockIdle
                                onActivated: appController.simulateError()
                            }

                            ActionButton {
                                objectName: "discardButton"
                                width: parent.width
                                label: "Antwort verwerfen"
                                enabled: appController.hasAnswer
                                onActivated: appController.discardAnswer()
                            }

                            ActionButton {
                                objectName: "resetButton"
                                width: parent.width
                                label: "Zurücksetzen"
                                onActivated: appController.reset()
                            }

                            ActionButton {
                                objectName: "emptyButton"
                                width: parent.width
                                label: "Seite ohne Linien simulieren"
                                enabled: root.mockIdle
                                onActivated: appController.simulateEmpty()
                            }

                            Text {
                                text: "Seitenquelle: " + appController.pageSourceMode.toUpperCase()
                                color: ink
                                font.pixelSize: 12
                                font.bold: true
                            }

                            Text {
                                text: appController.pageCaptureStatus
                                textFormat: Text.PlainText
                                color: inkSoft
                                font.pixelSize: 12
                                wrapMode: Text.WordWrap
                                width: parent.width
                            }
                        }
                    }

                    Text {
                        anchors.top: parent.top
                        anchors.topMargin: 10
                        anchors.left: toolsViewport.left
                        text: toolsViewport.contentHeight > toolsViewport.height ? "Aktionen · wischen zum Scrollen" : "Aktionen"
                        color: inkSoft
                        font.pixelSize: 11
                    }
                }
            }
        }
    }
}
