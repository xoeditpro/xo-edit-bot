"""سيرفر جاهز: one zip that runs a modded Minecraft server.

Contents: the mods for the chosen pack, a tuned server.properties, eula.txt,
start.bat, start.sh, a note naming the loader and version to install, and a
short Arabic guide. The server jar itself is not shipped: it is the loader's
own installer and the guide says exactly which one to run.
"""
import os
import zipfile

import config
import mcpack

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
# شغّل السيرفر: ./start.sh
# لازم تكون مركّب اللودر الأول (شوف README-AR.txt)
java -Xms2G -Xmx2G -XX:+UseG1GC -jar server.jar nogui
"""

START_BAT = """@echo off
REM شغّل السيرفر بالدبل كليك. لازم تكون مركّب اللودر الأول (شوف README-AR.txt)
java -Xms2G -Xmx2G -XX:+UseG1GC -jar server.jar nogui
pause
"""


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
        "4) افتح eula.txt وغيّر eula=false إلى eula=true لو أنت موافق على شروط Mojang.",
        "5) شغّل start.bat على ويندوز أو ./start.sh على لينكس/ماك.",
        "6) أول تشغيل بياخد وقت وهو بيعمل العالم، استنى لحد ما تكتب done في الكونسول.",
        "",
        "ملاحظات:",
        "- فولدر mods فيه كل المودات المطلوبة، متشيلش منها حاجة.",
        "- الإصدارات في MODS.txt لو حبيت تتأكد بنفسك من Modrinth.",
        "- الذاكرة في start.sh مضبوطة على 2 جيجا، غيّرها لو عندك رام أكتر.",
        "- السيرفر بيفتح على البورت 25565، لازم تفتحه في الراوتر أو الفايروول.",
        "",
    ]
    if affiliate:
        lines = (["محتاج السيرفر يشتغل 24 ساعة والجهاز بتاعك مقفول؟",
                  "هوستينج ماينكرافت جاهز (شركاؤنا):", affiliate, ""] + lines)
        lines += ["نصيحة: لو هتشغله على هوستينج، ارفع فولدر mods والملفات دي زي ما هي.", ""]
    lines += ["الملفات دي اتبنت من Modrinth، وكل مود فيها بملفه الأصلي.", ""]
    return "\n".join(lines)


def build(version, loader, style, style_ar, workdir, progress=None):
    """Build the zip and return (zip_path, mods). Raises mcpack.PackError."""
    picks = mcpack.build_pack(version, loader, style, want=10)
    pack = mcpack.download_pack(picks, workdir, progress=progress)
    if not pack:
        raise mcpack.PackError("no jars could be downloaded")
    name = f"craftmods-server-{version}-{loader}.zip"
    path = os.path.join(workdir, name)
    mods = [{"title": e["title"], "version": e.get("version", {}).get("version_number", ""),
             "file": os.path.basename(e["path"]), "bytes": e.get("bytes", 0)} for e in pack]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for e in pack:
            z.write(e["path"], f"mods/{os.path.basename(e['path'])}")
        z.writestr("server.properties", SERVER_PROPERTIES)
        z.writestr("eula.txt", "# اقرأ الشروط: https://aka.ms/MinecraftEULA\n"
                               "# حوّل false إلى true لو أنت موافق، وبعدها شغّل السيرفر.\n"
                               "eula=false\n")
        z.writestr("start.sh", START_SH)
        z.writestr("start.bat", START_BAT)
        z.writestr("README-AR.txt", guide(version, loader, style_ar, mods, config.AFFILIATE_URL))
        z.writestr("MODS.txt", "\n".join(f"{m['title']} {m['version']} -> mods/{m['file']}" for m in mods) + "\n")
    return path, mods
