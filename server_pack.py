"""سيرفر جاهز: one zip that turns a clean Minecraft server into the chosen pack.

The zip carries only our own work: a tuned server.properties, eula.txt,
start.bat, start.sh, a manifest of the exact mod files with their Modrinth
links and licences, two small fetch scripts, and the Arabic guide. The mod
jars themselves are not shipped: they are other authors' files, many of them
under licences that do not allow redistribution or resale, so the buyer's own
machine downloads them from Modrinth with the script we ship.
"""
import json
import os
import time
import zipfile

import config
import mcpack

API = mcpack.API
LOADER_HINT = {
    "fabric": ("Fabric", "https://fabricmc.net/use/server/"),
    "forge": ("Forge", "https://files.minecraftforge.net/net/minecraftforge/forge/"),
    "neoforge": ("NeoForge", "https://neoforged.net/"),
    "quilt": ("Quilt", "https://quiltmc.org/en/install/server/"),
}

SERVER_PROPERTIES = """# CraftMods - سيرفر جاهز
# إعدادات متوازنة لسيرفر مودات صغير (٢ إلى ١٠ لاعبين)
motd=سيرفر CraftMods الجاهز
server-port=25565
max-players=10
online-mode=true
view-distance=8
simulation-distance=6
sync-chunk-writes=false
spawn-protection=16
enable-command-block=false
allow-flight=true
allow-nether=true
difficulty=normal
gamemode=survival
pvp=true
white-list=false
enforce-whitelist=false
level-name=world
level-seed=
max-tick-time=60000
network-compression-threshold=256
prevent-proxy-connections=false
require-resource-pack=false
"""

START_SH = """#!/bin/sh
# Run the server: ./start.sh
# Install the loader first (see README-AR.txt), then run fetch-mods.sh once.
java -Xms2G -Xmx2G -XX:+UseG1GC -jar server.jar nogui
"""

START_BAT = """@echo off
REM Run the server by double-clicking. Install the loader first (README-AR.txt),
REM then run fetch-mods.bat once to download the mods.
java -Xms2G -Xmx2G -XX:+UseG1GC -jar server.jar nogui
pause
"""

FETCH_SH = """#!/bin/sh
# Download every mod in mods.txt from Modrinth into ./mods
mkdir -p mods
fail=0
while read -r url name; do
  [ -z "$url" ] && continue
  [ -z "$name" ] && continue
  if [ -f "mods/$name" ]; then echo "have $name"; continue; fi
  echo "downloading $name"
  curl -fL --retry 3 --retry-delay 2 -o "mods/$name" "$url" || { echo "FAILED $name"; fail=1; }
done < mods.txt
if [ "$fail" = "0" ]; then echo "All mods downloaded."; else echo "Some downloads failed, run this script again."; fi
"""

FETCH_BAT = """@echo off
REM Download every mod in mods.txt from Modrinth into .\\mods
if not exist mods mkdir mods
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$fail=0; Get-Content mods.txt | ForEach-Object { $l=$_.Trim(); if ($l -match '^(\\S+)\\s+(\\S+)$') { $url=$Matches[1]; $name=$Matches[2]; $out=Join-Path 'mods' $name; if (Test-Path $out) { Write-Host ('have '+$name) } else { Write-Host ('downloading '+$name); try { Invoke-WebRequest -Uri $url -OutFile $out -UseBasicParsing } catch { Write-Host ('FAILED '+$name); $fail=1 } } } }; if ($fail -eq 0) { Write-Host 'All mods downloaded.' } else { Write-Host 'Some downloads failed, run this file again.' }"
pause
"""


def _license(project_id):
    """Licence id/name of one project, from Modrinth. Empty on any failure."""
    try:
        p = mcpack._get(f"{API}/project/{project_id}") or {}
        lic = p.get("license") or {}
        return {"id": lic.get("id", ""), "name": lic.get("name", "")}
    except Exception:
        return {"id": "", "name": ""}


def manifest(version, loader, style, picks):
    mods = []
    for e in picks:
        f = e.get("file") or {}
        mods.append({
            "title": e["title"],
            "slug": e.get("slug", ""),
            "project_id": e.get("project_id", ""),
            "version_number": (e.get("version") or {}).get("version_number", ""),
            "filename": f.get("filename", ""),
            "url": f.get("url", ""),
            "sha1": f.get("hashes", {}).get("sha1", ""),
            "bytes": f.get("size", 0),
            "license": _license(e.get("project_id", "")),
        })
    return {"built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "minecraft": version, "loader": loader, "style": style, "mods": mods}


def guide(version, loader, style_ar, mods, affiliate=""):
    label, url = LOADER_HINT.get(loader, (loader, ""))
    lines = [
        "سيرفر CraftMods الجاهز",
        "======================",
        "",
        f"نسخة ماينكرافت: {version}",
        f"اللودر المطلوب: {label}",
        f"نوع الباك: {style_ar}",
        f"عدد المودات: {len(mods)}",
        "",
        "خطوات التشغيل:",
        f"1) نزّل مُنصّب {label} من الموقع الرسمي: {url}",
        f"2) شغّل المُنصّب واختار install server، وحدد فولدر السيرفر ده، ونسخة {version}.",
        "   (فabric: installer --installServer . / فورج: java -jar installer.jar --installServer)",
        "3) بعد ما يخلص، هتلاقي ملف server.jar في نفس الفولدر.",
        "4) نزّل المودات: على ويندوز دوس دبل كليك على fetch-mods.bat،",
        "   وعلى لينكس/ماك شغّل: sh fetch-mods.sh",
        "   (محتاج نت مرة واحدة، بينزّل نفس الملفات من Modrinth مباشرة)",
        "5) افتح eula.txt وغيّر eula=false إلى eula=true لو أنت موافق على شروط Mojang.",
        "6) شغّل start.bat على ويندوز أو ./start.sh على لينكس/ماك.",
        "7) أول تشغيل بياخد وقت وهو بيعمل العالم، استنى لحد ما تكتب done في الكونسول.",
        "",
        "ملاحظات:",
        "- المودات مش جوه الملف: الملف فيه أسماؤها وروابطها الرسمية على Modrinth (mods.txt و MANIFEST.json)،",
        "  والسكريبت بينزّلها من عندهم. كده كل مود بيوصلك من مصدره الأصلي وبنفس ملفه.",
        "- لو سكريبت التنزيل وقع في مود، شغّله تاني، بيكمّل اللي ناقص.",
        "- MANIFEST.json فيه بصمة sha1 لكل ملف لو حبيت تتأكد إنه سليم.",
        "- الذاكرة في start.sh مضبوطة على 2 جيجا، غيّرها لو عندك رام أكتر.",
        "- السيرفر بيفتح على البورت 25565، لازم تفتحه في الراوتر أو الفايروول.",
        "",
    ]
    if affiliate:
        lines = (["محتاج السيرفر يشتغل 24 ساعة والجهاز بتاعك مقفول؟",
                  "هوستينج ماينكرافت جاهز (شركاؤنا):", affiliate, ""] + lines)
        lines += ["نصيحة: لو هتشغله على هوستينج، ارفع فولدر mods والملفات دي زي ما هي.", ""]
    lines += ["الباك مبني من مودات Modrinth المجانية، وكل مود لصاحبه وبترخيصه (شوف MANIFEST.json).", ""]
    return "\n".join(lines)


def build(version, loader, style, style_ar, workdir, progress=None):
    """Build the bundle zip. Returns (zip_path, mods). Raises mcpack.PackError."""
    os.makedirs(workdir, exist_ok=True)
    picks = mcpack.build_pack(version, loader, style, want=10, progress=progress)
    if not picks:
        raise mcpack.PackError("no mods for this version and loader")
    man = manifest(version, loader, style, picks)
    mods = man["mods"]
    name = f"craftmods-server-{version}-{loader}.zip"
    path = os.path.join(workdir, name)
    mods_txt = "".join(f"{m['url']} {m['filename']}\n" for m in mods if m["url"] and m["filename"])
    readable = "\n".join(
        f"{m['title']} {m['version_number']}\n  mods/{m['filename']}\n  {m['url']}\n"
        f"  الترخيص: {m['license']['id'] or '?'} · البصمة: {m['sha1'][:12]}" for m in mods) + "\n"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("mods.txt", mods_txt)
        z.writestr("MANIFEST.json", json.dumps(man, ensure_ascii=False, indent=2))
        z.writestr("MODS.txt", readable)
        z.writestr("server.properties", SERVER_PROPERTIES)
        z.writestr("eula.txt", "# اقرأ الشروط: https://aka.ms/MinecraftEULA\n"
                               "# حوّل false إلى true لو أنت موافق، وبعدها شغّل السيرفر.\n"
                               "eula=false\n")
        z.writestr("start.sh", START_SH)
        z.writestr("start.bat", START_BAT)
        z.writestr("fetch-mods.sh", FETCH_SH)
        z.writestr("fetch-mods.bat", FETCH_BAT)
        z.writestr("README-AR.txt", guide(version, loader, style_ar, mods, config.AFFILIATE_URL))
    return path, mods
