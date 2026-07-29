from app.clients.snow import ServiceNowClient
from app.parser.monitoring_parser import MonitoringParser
state = {}
client = ServiceNowClient()

def fetch_incident(state):

    print("===== FETCH INCIDENT =====")

    state["incident"] = client.get_incident("INC0010021")

    print(state)

def parse_monitoring(state):

    print("===== PARSE =====")

    state["context"] = MonitoringParser.parse(
        state["incident"]
    )

    print(state)


fetch_incident(state)
parse_monitoring(state)
 