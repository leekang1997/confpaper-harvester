from confpaper_harvester import HarvestConfig, harvest_papers


config = HarvestConfig(
    targets={
        "acl": ["2025"],
        "iclr": ["2025"],
        "neurips": ["2024"],
    },
    keywords=[
        "language model",
        "multimodal",
        "agent",
        "time series",
    ],
    base_download_dir="./downloads",
)

results = harvest_papers(config)
print(results)
