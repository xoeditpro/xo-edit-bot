"""CraftMods: aiogram 3 app served as a webhook on Render's free instance."""
import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.client.telegram import TelegramAPIServer
from aiogram.types import Update
import aiohttp
from aiohttp import web

import config
import db
import modrinth
import bedrock
import catalog
import onboard
import prefs
import pack
import shop
import premium_ui
import premium_admin
import ticket_admin
import ticket_flow
import translate

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("craftmods")


def make_bot():
    session = AiohttpSession()
    if config.API_BASE != "https://api.telegram.org":
        session = AiohttpSession(api=TelegramAPIServer.from_base(config.API_BASE))
    return Bot(token=config.BOT_TOKEN, session=session,
               default=DefaultBotProperties(parse_mode=ParseMode.HTML))


async def keepalive_loop():
    """Ask our own public URL so the free instance does not spin down.

    Render counts only requests that arrive through its proxy, so this goes to
    the public hostname and not to 127.0.0.1. A failed tick is logged and the
    next one retries; nothing here is allowed to raise into the app.
    """
    if not config.KEEPALIVE_ENABLED or not config.KEEPALIVE_URL:
        return
    tick = 0
    while True:
        await asyncio.sleep(max(60, config.KEEPALIVE_SEC))
        tick += 1
        try:
            timeout = aiohttp.ClientTimeout(total=90)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(config.KEEPALIVE_URL) as resp:
                    code = resp.status
            if code != 200:
                log.info("[ka] tick=%s status=%s", tick, code)
            elif tick % 6 == 0:
                log.info("[ka] warm tick=%s status=%s every=%ss",
                         tick, code, config.KEEPALIVE_SEC)
        except Exception as e:
            log.info("[ka] tick=%s failed %s", tick, type(e).__name__)


async def main():
    if not config.BOT_TOKEN:
        sys.exit("BOT_TOKEN missing")
    bot = make_bot()
    dp = Dispatcher()
    await db.connect()
    await prefs.load()
    await translate.load_saved()
    dp.include_router(pack.router)
    dp.include_router(onboard.router)
    dp.include_router(bedrock.router)
    dp.include_router(shop.router)
    dp.include_router(premium_ui.router)
    dp.include_router(premium_admin.router)
    dp.include_router(ticket_flow.router)
    dp.include_router(ticket_admin.router)
    dp.include_router(catalog.router)
    log.info("routers: pack_cb=%d catalog_cb=%d catalog_msg=%d ticket_cb=%d ticket_msg=%d",
             len(pack.router.callback_query.handlers),
             len(catalog.router.callback_query.handlers),
             len(catalog.router.message.handlers),
             len(ticket_flow.router.callback_query.handlers)
             + len(ticket_admin.router.callback_query.handlers),
             len(ticket_flow.router.message.handlers)
             + len(ticket_admin.router.message.handlers))

    me = await bot.get_me()
    log.info("me: %s", me.username)
    # One line that proves what every send uses: with no parse_mode Telegram
    # shows <b> tags as literal text in the chat.
    log.info("default parse_mode: %s", bot.default.parse_mode)
    log.info("shop: price=%s stars, sales_enabled=%s, affiliate=%s",
             config.SERVER_PRICE_STARS, config.SALES_ENABLED,
             "set" if config.AFFILIATE_URL else "empty")
    log.info("premium: price=%s stars, sales_open=%s, manual=%s, ai=%s",
             config.PREMIUM_PRICE_STARS, config.PREMIUM_SALES_ENABLED,
             config.PREMIUM_MANUAL_ENABLED, config.PREMIUM_AI_ENABLED)
    try:
        await bot.set_my_commands([
            {"command": "start", "description": "القائمة الرئيسية"},
            {"command": "search", "description": "بحث"},
            {"command": "server", "description": "سيرفر جاهز"},
            {"command": "terms", "description": "الشروط والأحكام"},
            {"command": "paysupport", "description": "دعم الدفع"},
            {"command": "help", "description": "مساعدة"},
        ])
    except Exception as e:
        log.warning("set_my_commands: %s", e)

    if config.WEBHOOK_URL:
        hook = f"{config.WEBHOOK_URL}/{config.WEBHOOK_SECRET}"
        await bot.set_webhook(hook, allowed_updates=["message", "callback_query"])
        log.info("webhook %s", hook)

    # The Bedrock pages people land on should already be Arabic, and the work is
    # only needed until the database has it, so it never holds up startup.
    asyncio.create_task(bedrock.warm())
    asyncio.create_task(keepalive_loop())
    log.info("keepalive: url=%s every=%ss on=%s", config.KEEPALIVE_URL,
             config.KEEPALIVE_SEC, config.KEEPALIVE_ENABLED)

    async def health(request):
        return web.Response(text="CraftMods alive")

    async def telegram(request):
        try:
            update = Update.model_validate(await request.json(), context={"bot": bot})
            await dp.feed_update(bot, update)
        except Exception:
            log.exception("update failed")
        return web.Response(text="ok")

    app = web.Application()
    app.router.add_get("/", health)
    app.router.add_post(f"/{config.WEBHOOK_SECRET}", telegram)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", config.PORT)
    await site.start()
    log.info("webhook server on %s", config.PORT)
    while True:
        await asyncio.sleep(3600)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    finally:
        asyncio.run(modrinth.close())
