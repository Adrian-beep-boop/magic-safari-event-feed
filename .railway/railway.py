from railway_sdk import define_railway, github, project, service
# This repository manages only its own resources in the environment. Other
# repositories export their own partial name.
# See https://docs.railway.com/infrastructure-as-code#multi-repo-projects
PARTIAL = "api"
@define_railway
def main(ctx=None):
    api = service(
        "api",
        source=github("Adrian-beep-boop/magic-safari-event-feed"),
        build={ "buildEnvironment": "V3", "builder": "RAILPACK" },
        start="uvicorn event_feed.api.app:app --host 0.0.0.0 --port $PORT",
        healthcheck="/health",
        healthcheckTimeout=60,
        replicas={ "sfo": 1 },
    )
    return project("magic-safari-event-feed", variables={"managed": False}, resources=[api])
