"""Item registry — pure data. New items = one new row here."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ItemDef:
    id: str
    name: str
    kind: str  # weapon | armor | consumable | material | quest
    description: str = ""
    price: int = 0  # buy price in «سکه خاطره» (fictional currency)
    attack: int = 0
    defense: int = 0
    max_hp_bonus: int = 0
    heal: int = 0  # for consumables


_ITEMS = [
    # weapons
    ItemDef("novice_blade", "تیغه تازه‌کار", "weapon", "اولین سلاح وارث وصیت‌نامه.", attack=3),
    ItemDef("traveler_sword", "شمشیر مسافر", "weapon", "تیغه‌ای مطمئن برای جاده‌های طولانی.", price=180, attack=8),
    ItemDef("tesla_rifle", "تفنگ تسلا", "weapon", "ساخته تسلا؛ برقش قبل از شلیک صدا می‌دهد.", price=650, attack=16),
    ItemDef("einstein_cane", "عصای انیشتین", "weapon", "نسبیت را به ضربه تبدیل می‌کند.", price=700, attack=15),
    ItemDef("beethoven_synth_blade", "تیغه سینتی‌سایزر بتهوون", "weapon", "هر ضربه یک نت؛ هر نت یک یادآوری که باخ گوش می‌دهد.", price=550, attack=13),
    ItemDef("freud_mirror_blade", "تیغه آینه‌ای فروید", "weapon", "دشمن مجبور می‌شود خودش را ببیند.", price=800, attack=18),
    # armor
    ItemDef("traveler_cloak", "شنل مسافر", "armor", "نه چندان زره، اما گرم و امیدوار.", defense=2),
    ItemDef("newton_plate", "زره صفحه‌ای نیوتن", "armor", "برای هر عملی عکس‌العملی وجود دارد؛ این زره عکس‌العمل را کم می‌کند.", price=420, defense=7, max_hp_bonus=15),
    ItemDef("steel_mail", "زنجیرپوش فولادی", "armor", "سنگین، قابل اعتماد، کمی بیش از حد صادق.", price=380, defense=6),
    ItemDef("faith_robe", "جامه ایمان", "armor", "بافت زرتشت؛ در تاریکی آرام‌تر می‌شوی.", price=500, defense=5, max_hp_bonus=30),
    # consumables
    ItemDef("bread_meal", "نان گرم", "consumable", "نان تازه؛ دنیا هنوز خوب است.", price=25, heal=35),
    ItemDef("healing_tea", "چای آرامش", "consumable", "بوی بابونه و یک نفس عمیق.", price=40, heal=55),
    ItemDef("davinci_potion", "معجون داوینچی", "consumable", "داوینچی می‌گوید «هر سه‌تاش امتحان شده‌ست»؛ اما خودش کدام را خورده؟", price=90, heal=70),
    ItemDef("dio_anthem", "سرود دیو", "consumable", "یک نغمه از رانی جیمز دیو؛ زخم‌ها عقب می‌نشینند.", price=120, heal=90),
    # materials / quest items
    ItemDef("old_memory", "خاطره کهنه", "material", "قابل فروش به فروشندگان خاطره.", price=60),
    ItemDef("unsweetened_cookie", "شیرینی بدون شکر", "quest", "دستمال کاغذی نیست؛ واقعاً شیرینی است. لینکلن قسم خورده."),
    ItemDef("letter_of_passage", "نامه عبور از دریا", "quest", "مهر موسی؛ دریا راه را باز می‌کند."),
    ItemDef("synth_keyboard", "کیبورد سینتی‌سایزر", "quest", "بتهوون با آن موسیقی مدرن می‌سازد."),
    ItemDef("testament_key", "کلید وصیت‌نامه", "quest", "کلید نهایی قلعه امید دانا."),
]

ITEMS: dict[str, ItemDef] = {i.id: i for i in _ITEMS}


def get_item(item_id: str) -> ItemDef:
    try:
        return ITEMS[item_id]
    except KeyError:
        raise KeyError(f"unknown item {item_id!r}") from None
