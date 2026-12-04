#!/usr/bin/env python3
"""Fetch real public GitHub data (+ optional free weather) into data/github.json.

Never invents numbers: anything that can't be fetched is stored as null and the
renderer hides or marks it. If the whole fetch fails, the previous cache is kept.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import urllib.request

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CFG = json.load(open(os.path.join(ROOT, "profile.config.json"), encoding="utf-8"))
OUT = os.path.join(ROOT, "data", "github.json")
USER = CFG["username"]
TOKEN = os.environ.get("GITHUB_TOKEN", "")


def get(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "pixel-studio-profile", **(headers or {})})
    if TOKEN and "api.github.com" in url:
        req.add_header("Authorization", f"bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def gql(query, **variables):
    out = get("https://api.github.com/graphql", json.dumps({"query": query, "variables": variables}).encode(),
              {"Content-Type": "application/json"})
    if out.get("errors"):
        raise RuntimeError(out["errors"])
    return out["data"]


def fetch_github():
    user = get(f"https://api.github.com/users/{USER}")
    data = {
        "name": user.get("name") or USER, "login": user["login"], "bio": user.get("bio"),
        "location": user.get("location"), "followers": user.get("followers"), "following": user.get("following"),
        "public_repos": user.get("public_repos"), "created_at": user.get("created_at"),
        "repos": [], "languages": {}, "language_colors": {}, "events": [], "calendar": None,
    }
    repos = get(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed")
    skip = {USER.lower()}  # the profile repo itself isn't a project
    for r in repos:
        if r["fork"] or r["name"].lower() in skip:
            continue
        data["repos"].append({
            "name": r["name"], "description": r.get("description"), "url": r["html_url"],
            "homepage": r.get("homepage") or None, "language": r.get("language"),
            "stars": r["stargazers_count"], "forks": r["forks_count"], "pushed_at": r["pushed_at"],
        })

    if TOKEN:
        # language bytes + official colours in one query
        q = """query($login:String!){ user(login:$login){
          repositories(first:100, ownerAffiliations:OWNER, privacy:PUBLIC, isFork:false){ nodes{ name
            languages(first:20){ edges{ size node{ name color } } } } }
          contributionsCollection{ contributionCalendar{ totalContributions
            weeks{ contributionDays{ contributionCount date } } } } } }"""
        u = gql(q, login=USER)["user"]
        for node in u["repositories"]["nodes"]:
            if node["name"].lower() in skip:
                continue
            for e in node["languages"]["edges"]:
                n = e["node"]["name"]
                data["languages"][n] = data["languages"].get(n, 0) + e["size"]
                data["language_colors"][n] = e["node"]["color"]
        cal = u["contributionsCollection"]["contributionCalendar"]
        data["calendar"] = {
            "total": cal["totalContributions"],
            "days": [[d["date"], d["contributionCount"]] for w in cal["weeks"] for d in w["contributionDays"]],
        }
    else:  # REST fallback for languages (no colours, no calendar)
        for r in data["repos"]:
            for n, size in get(f"https://api.github.com/repos/{USER}/{r['name']}/languages").items():
                data["languages"][n] = data["languages"].get(n, 0) + size

    for e in get(f"https://api.github.com/users/{USER}/events/public?per_page=50"):
        repo = e["repo"]["name"].split("/")[-1]
        if repo.lower() in skip:
            continue
        kind = {"PushEvent": "PUSH", "CreateEvent": "NEW", "PullRequestEvent": "PR", "IssuesEvent": "ISSUE",
                "ReleaseEvent": "RELEASE", "WatchEvent": "STAR"}.get(e["type"])
        if kind:
            data["events"].append({"kind": kind, "repo": repo, "date": e["created_at"][:10]})
    return data


def fetch_weather():
    w = CFG.get("weather") or {}
    if not w.get("enabled"):
        return None
    url = (f"https://api.open-meteo.com/v1/forecast?latitude={w['lat']}&longitude={w['lon']}"
           f"&current=weather_code,is_day,temperature_2m&timezone=auto")
    cur = get(url)["current"]
    code = cur["weather_code"]
    kind = ("rain" if code in range(51, 68) or code in range(80, 83) or code >= 95 else
            "snow" if code in range(71, 78) or code in (85, 86) else
            "cloudy" if code in (2, 3, 45, 48) else "clear")
    return {"kind": kind, "is_day": bool(cur["is_day"]), "temp_c": cur["temperature_2m"], "city": w.get("city")}


def main():
    old = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else None
    try:
        data = fetch_github()
    except Exception as exc:  # keep the last good snapshot
        print(f"GitHub fetch failed ({exc}); keeping cached data", file=sys.stderr)
        if not old:
            raise
        data = old
    try:
        data["weather"] = fetch_weather()
    except Exception as exc:
        print(f"weather unavailable ({exc})", file=sys.stderr)
        data["weather"] = None
    data["fetched_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    print(f"saved {OUT}: {len(data['repos'])} repos, {len(data['languages'])} languages, "
          f"calendar={'yes' if data.get('calendar') else 'no'}, weather={data.get('weather')}")


if __name__ == "__main__":
    main()
