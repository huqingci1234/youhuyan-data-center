#!/usr/bin/env python3
"""Maintain AVBox VOD config without deleting existing sources."""
import json, os, re, sys, time
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "avbox-vod.json")
REPORT = os.path.join(ROOT, "avbox-health.json")
UPSTREAM = "https://raw.githubusercontent.com/qist/tvbox/master/jsm.json"
COMMITS = "https://api.github.com/repos/qist/tvbox/commits?path=jsm.json&per_page=1"
UTC = timezone.utc

def get(url, timeout=12, headers=None):
    h = {"User-Agent": "Youhuyan-AVBox-Maintainer/1.0", "Accept": "application/vnd.github+json"}
    if headers: h.update(headers)
    req = Request(url, headers=h)
    with urlopen(req, timeout=timeout) as r:
        return r.read()

def urls_in_ext(ext):
    found=[]
    if isinstance(ext, str):
        if ext.startswith(("http://","https://")): found.append(ext)
    elif isinstance(ext, dict):
        for k,v in ext.items():
            if k.lower() in ("site","url","host","主页url","api") or isinstance(v, (str,list)):
                vals = v if isinstance(v,list) else [v]
                for x in vals:
                    if isinstance(x,str):
                        found += re.findall(r'https?://[^\s,，\]"\']+', x)
    return list(dict.fromkeys(found))

def probe(url):
    try:
        req=Request(url, headers={"User-Agent":"Mozilla/5.0 YouhuyanHealth/1.0", "Range":"bytes=0-512"})
        with urlopen(req, timeout=8) as r:
            return 200 <= r.status < 400
    except HTTPError:
        return False
    except Exception:
        return False

def main():
    with open(CONFIG, encoding="utf-8") as f: current=json.load(f)
    if not isinstance(current.get("sites"), list): raise ValueError("avbox-vod.json 缺少 sites 数组")
    now=datetime.now(UTC)
    report={"checked_at":now.isoformat(),"config":"avbox-vod.json","total_sources":len(current["sites"]),
            "policy":"只做HTTP连通性和JSON结构检查；不代表真机搜索/播放或4K画质实测",
            "failed_endpoints":[],"unknown_sources":[],"added_sources":[],"upstream_checked":False}
    failed=0
    for site in current["sites"]:
        endpoints=urls_in_ext(site.get("ext"))
        if not endpoints:
            report["unknown_sources"].append(site.get("key") or site.get("name") or "unknown")
            continue
        results=[(u,probe(u)) for u in endpoints]
        if not any(ok for _,ok in results):
            failed += 1
            report["failed_endpoints"].append({"key":site.get("key"),"urls":[u for u,_ in results]})
    # Only use an upstream snapshot whose jsm.json was updated in the last 15 days.
    try:
        commits=json.loads(get(COMMITS, headers={"Accept":"application/vnd.github+json"}))
        stamp=commits[0]["commit"]["committer"]["date"]
        updated=datetime.fromisoformat(stamp.replace("Z","+00:00"))
        if now-updated > timedelta(days=15):
            report["upstream_note"]="上游 jsm.json 最近提交超过15天，未导入候选源"
        else:
            upstream=json.loads(get(UPSTREAM).decode("utf-8-sig"))
            if isinstance(upstream,dict) and isinstance(upstream.get("sites"),list):
                report["upstream_checked"]=True
                existing={str(s.get("key","")).strip().lower() for s in current["sites"]}
                # Only add type=3 candidates explicitly labelled as 4K/HD/UHD.
                candidates=[]
                for s in upstream["sites"]:
                    label=" ".join(str(s.get(k,"")) for k in ("key","name","api"))
                    if s.get("type") != 3 or not re.search(r"4k|超清|高清|uhd",label,re.I):
                        continue
                    key=str(s.get("key","")).strip().lower()
                    if not key or key in existing: continue
                    candidates.append(s)
                # Add at most as many candidates as confirmed endpoint groups that failed.
                for s in candidates[:failed]:
                    current["sites"].append(s)
                    existing.add(str(s.get("key","")).strip().lower())
                    report["added_sources"].append({"key":s.get("key"),"name":s.get("name")})
                report["upstream_commit_date"]=stamp
                report["candidate_count"]=len(candidates)
            else:
                report["upstream_note"]="上游格式不符合预期，未导入"
    except Exception as e:
        report["upstream_note"]="上游获取或解析失败："+type(e).__name__
    report["failed_endpoint_groups"]=failed
    report["total_sources_after"]=len(current["sites"])
    # Never overwrite the live config with malformed or empty data.
    encoded=json.dumps(current,ensure_ascii=False,indent=2)+"\n"
    parsed=json.loads(encoded)
    if not parsed.get("sites") or any(s.get("type") not in (1, 3) for s in parsed["sites"]):
        raise ValueError("输出结构检查失败：仅允许标准 CMS type=1 与 Spider type=3")
    with open(CONFIG,"w",encoding="utf-8") as f: f.write(encoded)
    with open(REPORT,"w",encoding="utf-8") as f: json.dump(report,f,ensure_ascii=False,indent=2); f.write("\n")
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
