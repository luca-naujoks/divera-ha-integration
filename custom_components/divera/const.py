DOMAIN = "divera"

BASE_URL = "https://app.divera247.com/api/v2/pull/all"
JWT_URL = "https://app.divera247.com/api/v2/auth/jwt"
WS_URL = "wss://ws.divera247.com/ws"

CONF_ACCESS_KEY = "access_key"
CONF_UCR_ID = "ucr_id"
CONF_UCR_NAME = "ucr_name"
CONF_ACTIVE_MINUTES = "active_minutes"
DEFAULT_ACTIVE_MINUTES = 60

# Fallback-Polling-Intervall (Sekunden) falls WS-Verbindung unterbrochen ist
FALLBACK_POLL_INTERVAL = 300
# Wartezeit (Sekunden) vor erstem Verbindungsversuch nach Fehler
WS_RECONNECT_DELAY = 10
# Maximale Wartezeit (Sekunden) beim exponentiellen Backoff
WS_MAX_RECONNECT_DELAY = 300

ALARM_KEY_MAPPING: dict[str, str] = {
    "UNBEKANNT": "Unbekannte Lage",
    "FEU AUS": "Nachkontrolle Brand",
    "FEU K": "Kleinbrand",
    "FEU": "Brand",
    "FEU G": "Brand Groß",
    "FEU 2": "Brand 2",
    "FEU 3": "Brand 3",
    "FEU 4": "Brand 4",
    "FEU 5": "Brand 5",
    "FEU 6": "Brand 6",
    "FEU 7": "Brand 7",
    "TH K": "Technische Hilfe Klein",
    "TH": "Technische Hilfeleistung",
    "TH G": "Technische Hilfe Groß",
    "TH 2": "Technische Hilfe 2",
    "TH 3": "Technische Hilfe 3",
    "TH 4": "Technische Hilfe 4",
    "TH 5": "Technische Hilfe 5",
    "THAUST": "Auslaufende Betriebsstoffe",
    "THAUST K": "Auslaufende Betriebsstoffe Klein",
    "THAUST G": "Auslaufende Betriebsstoffe Groß",
    "THDRZF": "Gegenstand droht zu fallen",
    "THPDRZS": "Person droht zu springen",
    "THGAS": "Gasmeldung im Freien",
    "THGAS HAUS": "Gasmeldung im Gebäude",
    "THHÖHE": "Höhen- oder Tiefenrettung",
    "THTV": "Türöffnung",
    "TH G FLUG1": "Technische Hilfeleistung, an oder in einem Flugzeug leichter 7,5 Tonnen",
    "TH G FLUG2": "Technische Hilfeleistung, an oder in einem Flugzeug schwerer 7,5 Tonnen",
    "THTIER K": "Tierrettung Klein",
    "THTIER": "Tierrettung Nutztier",
    "THTIER G": "Tierrettung Groß",
    "NOTF 01 TV": "Notfalltüröffnung",
    "NOTF 11 TV": "Notfalltüröffnung mit Notarzt",
    "NOTF 01 DLK": "Rettungsdienst mit Hubrettungsfahrzeug",
    "NOTF 11 DLK": "Rettungsdienst mit Notarzt und Hubrettungsfahrzeug",
    "NOTF 01 ADIP G": "Rettungsdienst mit Schwerlastrettungswagen",
    "NIL": "Unbekannte Lage",
}

# Die Auslassungspunkte der Vorlage stehen für die jeweilige Alarmstufe.
_COMMON_SUFFIXES = {
    "BAHN": "Bahnbereich",
    "X": "Gefahr durch Gefahrstoffe",
    "Y": "Menschenleben in Gefahr",
    # R20 bezeichnet bei FEU 15 bis 20 Verletzte, bei TH 16 bis 20.
    **{
        f"R{stufe}": f"Rettungsdienst {stufe}"
        for stufe in (5, 10, 15, 20, 30, 40, 50, 75, 100, 125, 150)
    },
}
ALARM_SUFFIXES = {
    "FEU": {
        **_COMMON_SUFFIXES,
        "BMA": "Brandmeldeanlage",
        "RWM": "Rauchwarnmelder",
        "WALD": "Wald",
    },
    "TH": {
        **_COMMON_SUFFIXES,
        "WASSER": "Auf dem Wasser",
    },
}
