from railway_sdk import define_railway, github, preserve, project, service, volume
# This repository manages only its own resources in the environment. Other
# repositories export their own partial name.
# See https://docs.railway.com/infrastructure-as-code#multi-repo-projects
PARTIAL = "api"
@define_railway
def main(ctx=None):
    data = volume("api-data", region="sfo", sizeMB=5000)
    api = service(
        "api",
        source=github("Adrian-beep-boop/magic-safari-event-feed"),
        build={ "buildEnvironment": "V3", "builder": "RAILPACK" },
        start="uvicorn event_feed.api.app:app --host 0.0.0.0 --port $PORT",
        healthcheck="/health",
        healthcheckTimeout=60,
        replicas={ "sfo": 1 },
        volumeMounts={"/data": data},
        env={
            "DATABASE_PATH": "/data/feed.db",
            # Secret: the value is set in the Railway dashboard, never here.
            "EVENT_FEED_TOKEN": preserve(),
        },
    )
    return project("magic-safari-event-feed", variables={"managed": True}, resources=[api, data])
