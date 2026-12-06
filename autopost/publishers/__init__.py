from . import facebook, tiktok, zalo

PUBLISHERS = {
    "facebook": facebook.publish,
    "tiktok": tiktok.publish,
    "zalo": zalo.publish,
}
