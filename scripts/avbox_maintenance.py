#!/usr/bin/env python3
"""Safely audit AVBox VOD sources; never auto-import unverified sources."""
import json, os, re
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "avbox-vod.json")
REPORT = os.path.join(ROOT, "avbox-health.json")
UA = "Youhuyan-AVBox-Health/2.0"

def extract_urls(value):
    found = []
    if isinstance(value, str):
        found.extend(re.findall(r"https?://[^\\s,，;；\\]\\[\\}\"']+", value))
    elif isinstance(value, dict):
        for child in value.values():
            found.extend(extract_urls(child))
    elif isinstance(value, list):
        for child in value:
            found.extend(extract_urls(child))
    return list(dict.fromkeys(u.rstrip(".,，；;") for u in found))

def probe(url):
    req = Request(url, headers={"User-Agent": UA, "Range": "bytes=0-256"})
    try:
        with urlopen(req, timeout=10) as response:
            return {"url": url, "reachable": True, "http_status": response.status}
    except HTTPError as exc:
        # An HTTP response proves the host answered, but does not prove the API works.
        return {"url": url, "reachable": True, "http_status": exc.code, "note": "HTTP error response; API not verified"}
    except Exception as exc:
        return {"url": url, "reachable": False, "error": type(exc).__name__}

def main():
    with open(CONFIG, encoding="utf-8") as handle:
        config = json.load(handle)

    errors = []
    if not isinstance(config, dict):
        raise ValueError("配置顶层必须是 JSON 对象")
    sites = config.get("sites")
    if not isinstance(sites, list) or not sites:
        raise ValueError("sites 必须是非空数组")

    seen = set()
    records = []
    for index, site in enumerate(sites):
        if not isinstance(site, dict):
            errors.append(f"sites[{index}] 不是对象")
            continue
        key = str(site.get("key") or site.get("name") or f"index-{index}")
        if not site.get("key"):
            errors.append(f"{key}: 缺少 key")
        if site.get("type") not in (1, 3):
            errors.append(f"{key}: 不支持的 type={site.get('type')!r}")
        if key in seen:
            errors.append(f"{key}: key 重复")
        seen.add(key)
        if site.get("type") == 1 and not site.get("api"):
            errors.append(f"{key}: CMS 源缺少 api")
        if site.get("type") == 3 and not site.get("api"):
            errors.append(f"{key}: Spider 源缺少 api")

        urls = extract_urls(site.get("ext"))
        checks = [probe(url) for url in urls]
        records.append({
            "key": key,
            "type": site.get("type"),
            "endpoint_count": len(urls),
            "checks": checks,
            "status": ("unknown" if not checks else
                       "reachable" if any(item["reachable"] for item in checks) else "unreachable")
        })

    report = {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "config": "avbox-vod.json",
        "total_sources": len(sites),
        "source_type_counts": {
            "type_1_cms": sum(1 for item in sites if isinstance(item, dict) and item.get("type") == 1),
            "type_3_spider": sum(1 for item in sites if isinstance(item, dict) and item.get("type") == 3)
        },
        "validation": {"json_parse": "passed", "schema_errors": errors},
        "health_policy": "HTTP 连通性不等于 API 可用、搜索成功、播放成功或 4K 实测；unknown 表示配置中未提取到可探测 URL。",
        "sources": records,
        "auto_import": "disabled: 新源必须先经过接口结构、广告跳转、搜索和播放人工/专项验证，不因名称含4K而自动加入。",
        "config_modified": False
    }
    with open(REPORT, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
        handle.write("\\n")
    print(json.dumps({
        "total_sources": len(sites),
        "schema_errors": len(errors),
        "reachable": sum(1 for item in records if item["status"] == "reachable"),
        "unreachable": sum(1 for item in records if item["status"] == "unreachable"),
        "unknown": sum(1 for item in records if item["status"] == "unknown"),
        "config_modified": False
    }, ensure_ascii=False))

if __name__ == "__main__":
    main()
