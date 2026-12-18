"""Seed catalog. `color` drives the fallback page, `domain` drives the logo."""

SITES = [
    # social
    ("facebook",   "Facebook",        "https://www.facebook.com/login",              "social",   "#1877f2", "facebook.com"),
    ("instagram",  "Instagram",       "https://www.instagram.com/accounts/login/",    "social",   "#e1306c", "instagram.com"),
    ("x",          "X (Twitter)",     "https://x.com/i/flow/login",                   "social",   "#111111", "x.com"),
    ("tiktok",     "TikTok",          "https://www.tiktok.com/login",                 "social",   "#010101", "tiktok.com"),
    ("snapchat",   "Snapchat",        "https://accounts.snapchat.com/accounts/login", "social",   "#fffc00", "snapchat.com"),
    ("linkedin",   "LinkedIn",        "https://www.linkedin.com/login",               "social",   "#0a66c2", "linkedin.com"),
    ("reddit",     "Reddit",          "https://www.reddit.com/login/",                "social",   "#ff4500", "reddit.com"),
    ("pinterest",  "Pinterest",       "https://www.pinterest.com/login/",             "social",   "#e60023", "pinterest.com"),
    ("discord",    "Discord",         "https://discord.com/login",                    "social",   "#5865f2", "discord.com"),
    ("telegram",   "Telegram",        "https://web.telegram.org/a/",                  "social",   "#2aabee", "telegram.org"),
    # mail / big tech
    ("google",     "Google",          "https://accounts.google.com/signin",           "mail",     "#4285f4", "google.com"),
    ("gmail",      "Gmail",           "https://mail.google.com/",                     "mail",     "#ea4335", "gmail.com"),
    ("microsoft",  "Microsoft",       "https://login.microsoftonline.com/",           "mail",     "#0078d4", "microsoft.com"),
    ("outlook",    "Outlook",         "https://outlook.live.com/owa/",                "mail",     "#0072c6", "outlook.com"),
    ("yahoo",      "Yahoo",           "https://login.yahoo.com/",                     "mail",     "#6001d2", "yahoo.com"),
    ("proton",     "Proton Mail",     "https://mail.proton.me/",                      "mail",     "#6d4aff", "proton.me"),
    ("apple",      "Apple ID",        "https://appleid.apple.com/",                   "mail",     "#333333", "apple.com"),
    ("icloud",     "iCloud",          "https://www.icloud.com/",                      "mail",     "#3693f3", "icloud.com"),
    # finance
    ("paypal",     "PayPal",          "https://www.paypal.com/signin",                "finance",  "#003087", "paypal.com"),
    ("binance",    "Binance",         "https://accounts.binance.com/en/login",        "finance",  "#f0b90b", "binance.com"),
    ("coinbase",   "Coinbase",        "https://login.coinbase.com/",                  "finance",  "#0052ff", "coinbase.com"),
    ("kraken",     "Kraken",          "https://app.kraken.com/",                      "finance",  "#5741d9", "kraken.com"),
    ("revolut",    "Revolut",         "https://app.revolut.com/",                     "finance",  "#0666eb", "revolut.com"),
    # shopping / delivery
    ("amazon",     "Amazon",          "https://www.amazon.com/ap/signin",             "shopping", "#ff9900", "amazon.com"),
    ("ebay",       "eBay",            "https://signin.ebay.com/",                     "shopping", "#e53238", "ebay.com"),
    ("aliexpress", "AliExpress",      "https://login.aliexpress.com/",                "shopping", "#e62e04", "aliexpress.com"),
    ("dhl",        "DHL",             "https://www.dhl.com/global-en/home/tracking.html", "delivery", "#ffcc00", "dhl.com"),
    ("fedex",      "FedEx",           "https://www.fedex.com/en-us/home.html",        "delivery", "#4d148c", "fedex.com"),
    # media / streaming
    ("netflix",    "Netflix",         "https://www.netflix.com/login",                "media",    "#e50914", "netflix.com"),
    ("spotify",    "Spotify",         "https://accounts.spotify.com/login",           "media",    "#1db954", "spotify.com"),
    ("twitch",     "Twitch",          "https://www.twitch.tv/login",                  "media",    "#9146ff", "twitch.tv"),
    ("disney",     "Disney+",         "https://www.disneyplus.com/login",             "media",    "#113ccf", "disneyplus.com"),
    ("primevideo", "Prime Video",     "https://www.primevideo.com/",                  "media",    "#00a8e1", "primevideo.com"),
    ("youtube",    "YouTube",         "https://accounts.google.com/ServiceLogin?service=youtube", "media", "#ff0000", "youtube.com"),
    # dev / work
    ("github",     "GitHub",          "https://github.com/login",                     "dev",      "#24292f", "github.com"),
    ("gitlab",     "GitLab",          "https://gitlab.com/users/sign_in",             "dev",      "#fc6d26", "gitlab.com"),
    ("dropbox",    "Dropbox",         "https://www.dropbox.com/login",                "dev",      "#0061ff", "dropbox.com"),
    ("adobe",      "Adobe",           "https://auth.services.adobe.com/",             "dev",      "#ff0000", "adobe.com"),
    ("zoom",       "Zoom",            "https://zoom.us/signin",                       "dev",      "#2d8cff", "zoom.us"),
    ("notion",     "Notion",          "https://www.notion.so/login",                  "dev",      "#111111", "notion.so"),
    # gaming
    ("steam",      "Steam",           "https://store.steampowered.com/login/",        "gaming",   "#1b2838", "steampowered.com"),
    ("epicgames",  "Epic Games",      "https://www.epicgames.com/account/password",   "gaming",   "#2a2a2a", "epicgames.com"),
    ("roblox",     "Roblox",          "https://www.roblox.com/login",                 "gaming",   "#e2231a", "roblox.com"),
    ("riotgames",  "Riot Games",      "https://auth.riotgames.com/",                  "gaming",   "#d32936", "riotgames.com"),
    ("battlenet",  "Battle.net",      "https://account.battle.net/login",             "gaming",   "#00aeff", "battle.net"),
]

CATEGORIES = ["social", "mail", "finance", "shopping", "delivery", "media", "dev", "gaming", "custom"]