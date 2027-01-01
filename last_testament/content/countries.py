"""Continent map — data-driven regions, travel graph and unlock rules.

Unlock rules are dicts evaluated by the engine:
  {"level": int, "boss": enemy_id, "quest": quest_id, "war_stage": int}
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class CountryDef:
    id: str
    name_fa: str
    name_en: str
    description: str
    bonfire_name: str
    neighbors: tuple[str, ...]
    unlock: dict = field(default_factory=dict)
    npc_ids: tuple[str, ...] = ()
    spawn_enemy_ids: tuple[str, ...] = ()
    boss_ids: tuple[str, ...] = ()
    style: str = "castle"      # pixel-art building style key
    palette: tuple[str, str, str] = ("#1b1035", "#4a2a6b", "#d9a441")  # sky top, sky low, accent
    music_mood: str = ""

    def is_unlocked_for(self, player) -> bool:
        u = self.unlock
        if "level" in u and player.level < u["level"]:
            return False
        if "boss" in u and u["boss"] not in player.defeated_bosses:
            return False
        if "quest" in u and u["quest"] not in player.completed_quests \
                and player.quest_progress.get(u["quest"], {}).get("stage", 0) < 1:
            # starting the quest is enough to step onto the road
            return False
        return True


def _n(id, fa, en, desc, bonfire, neighbors, npcs=(), spawns=(), bosses=(),
       style="castle", palette=("#1b1035", "#4a2a6b", "#d9a441"), music="", unlock=None):
    return CountryDef(id, fa, en, desc, bonfire, tuple(neighbors), unlock or {},
                      tuple(npcs), tuple(spawns), tuple(bosses), style, palette, music)


COUNTRIES: dict[str, CountryDef] = {c.id: c for c in [
    _n("persia", "ایران", "Persia", "آغاز وصیت‌نامه؛ خاک، آتش‌بانی و مربیان نیوتن، تسلا و زرتشت.",
       "آتش‌بانیِ دهکده آغاز", ("india", "arabia", "egypt", "japan"),
       npcs=("hichkas", "dio", "reza_pahlavi", "armin_navabi", "ali_daei", "tesla", "newton", "zoroaster", "kourosh_yaghmaei", "ostad_shojaei", "ruhollah_khomeini", "ali_khamenei", "mojtaba_khamenei", "cyrus", "reza_shah"),
       spawns=("road_bandit", "wild_dog"), bosses=("jesus_first", "ebi", "hawking"),
       style="castle", palette=("#241032", "#7a3b2e", "#e0a83c"), music="دف و نیِ دورِ آتش"),
    _n("india", "هند", "India", "مرتاض فرشید و فیزیک‌دان تازه‌پروفسور حسین شهیدی؛ بودا در سکوتش مینی‌باس است.",
       "آتش‌بانیِ کنار گنگ", ("persia", "arabia"),
       npcs=("farshid", "hossein_shahidi", "buddha"), spawns=("temple_guard", "sand_scorpion"),
       bosses=("buddha",), unlock={"level": 2},
       style="dome", palette=("#0d2b3e", "#1f6f6b", "#e8b64c"), music="تنبورِ سحرگاهی"),
    _n("arabia", "عربستان", "Arabia", "سرزمینِ نمادها و مسابقه مدح؛ صحنه‌ها در این سرزمین نمادین و محترمانه‌اند.",
       "آتش‌بانیِ کاروانسرای نور", ("persia", "india", "egypt"),
       npcs=("muhammad", "imam_ali", "imam_hussain"), spawns=("caravan_raider", "dune_hound"),
       bosses=(), unlock={"level": 2},
       style="dome", palette=("#2b1a4d", "#8a5aa0", "#f2c14e"), music="عودِ شبانه"),
    _n("egypt", "مصر", "Egypt", "موسی و دریای مهم؛ نامه عبور از این‌جا به اروپا راه می‌دهد.",
       "آتش‌بانیِ ساحل نیل", ("persia", "arabia"),
       npcs=("moses",), spawns=("pyramid_guard", "river_serpent"), bosses=(),
       unlock={"quest": "main_sea_passage"},
       style="pyramid", palette=("#33143a", "#a85b2a", "#ffd166"), music="نی و دایره‌زنگی"),
    _n("japan", "ژاپن", "Japan", "نیما شیرپور امپراطور است؛ چنگیز خان روی تخت خوابش برکنار مانده.",
       "آتش‌بانیِ زیر تورii".replace("تورii", "توریی"), ("persia", "poland"),
       npcs=("nima_shirpour", "genghis_khan", "mohsen_namjoo"), spawns=("ronin_duelist", "paper_shikigami"),
       bosses=(), unlock={"level": 3},
       style="torii", palette=("#101d42", "#7a2e4d", "#e05a7a"), music="شامیسنِ بارانی"),
    _n("poland", "لهستان", "Poland", "دروازه حمله نیما به اروپا؛ آریا کئوکسر، رستوران‌دار مافیای گوشت، این‌جاست.",
       "آتش‌بانیِ بازار قدیم", ("japan", "austria", "france"),
       npcs=("aria_keoxer",), spawns=("meat_mafia_thug", "winter_wolf"), bosses=(),
       unlock={"level": 4},
       style="castle", palette=("#16233f", "#3d5a80", "#c9d6df"), music="ویولنِ سردِ شمالی"),
    _n("austria", "اتریش", "Austria", "خیام پادشاه است؛ بتهوون سینتی‌سایزر می‌نوازد و باخ باسِ فوگ‌هاست؛ فروید آیتم جادویی می‌دهد.",
       "آتش‌بانیِ تالار وین", ("poland", "france", "italy", "spain"),
       npcs=("khayyam", "beethoven", "einstein", "freud"), spawns=("opera_ghost", "valve_knight"),
       bosses=("bach", "mossadegh_dracula"), unlock={"level": 5},
       style="church", palette=("#1d1430", "#5c3a6e", "#d4af37"), music="والسِ شکسته"),
    _n("france", "فرانسه", "France", "پاریس: شیرینی‌فروشی لینکلن، سندی و سگش، و دامون برزو که بازیکنان را وصل می‌کند.",
       "آتش‌بانیِ کنار شیرینی‌فروشی", ("poland", "austria", "spain", "italy"),
       npcs=("abraham_lincoln", "sandy", "damon_barzo"), spawns=("bakery_sentinel", "roof_gargoyle"),
       bosses=(), unlock={"level": 5},
       style="church", palette=("#14213d", "#4a3a6b", "#fca311"), music="آکاردئونِ نیمه‌شب"),
    _n("italy", "ایتالیا", "Italy", "داوینچی و معجون‌هایش؛ ماکیاولی و مهرداد رونقی؛ کنسرت فردی مرکوری.",
       "آتش‌بانیِ کارگاه داوینچی", ("austria", "france"),
       npcs=("davinci", "machiavelli", "mehrdad_ronaghi", "freddie_mercury"),
       spawns=("gondolier_duelist", "marble_soldier"), bosses=(),
       unlock={"level": 6},
       style="dome", palette=("#0f2e2e", "#2a6f5e", "#e9c46a"), music="ماندولینِ غروب"),
    _n("spain", "اسپانیا", "Spain", "مسی پادشاه است و سایه جدایی‌خواهی پرتغال روی تاجش سنگینی می‌کند.",
       "آتش‌بانیِ میدان توپ", ("austria", "france", "portugal"),
       npcs=("messi",), spawns=("matador_acolyte", "flamenco_blade"), bosses=(),
       unlock={"level": 6},
       style="castle", palette=("#2b1030", "#9c3848", "#f2a03d"), music="گیتار فلامنکو"),
    _n("portugal", "پرتغال", "Portugal", "رونالدو و یارانش برای جدایی از اسپانیا برنامه می‌ریزند.",
       "آتش‌بانیِ بندر لیسبون", ("spain",),
       npcs=("ronaldo",), spawns=("rebel_sailor", "sea_gull_knight"), bosses=(),
       unlock={"level": 7},
       style="ship", palette=("#0e2a47", "#177e89", "#ffd166"), music="فادوی دریایی"),
    _n("scandinavia", "اسکاندیناوی", "Scandinavia", "جورج بوش، امپراطور عصبانیِ سرما و برف.",
       "آتش‌بانیِ یخِ گرم", ("poland",),
       npcs=("george_bush",), spawns=("frost_berserk", "ice_wolf"), bosses=("george_bush",),
       unlock={"boss": "bach"},
       style="castle", palette=("#0b1e3a", "#3a6ea5", "#bfe3ff"), music="طبلِ جنگِ وایکینگی"),
    _n("greece", "یونان", "Greece", "الکساندر هنوز افق بعدی را می‌خواهد و افق بعدی تویی.",
       "آتش‌بانیِ ستون‌های شکسته", ("italy",),
       npcs=("alexander",), spawns=("hoplite_spear", "oracle_wraith"), bosses=("alexander",),
       unlock={"level": 8},
       style="columns", palette=("#12294d", "#52796f", "#f4d35e"), music="لیرِ باستانی"),
    _n("rome", "روم", "Rome", "سزار در تالار سنای خیالی‌اش منتظرت است؛ اعتماد ندارد، حق هم دارد.",
       "آتش‌بانیِ فروم", ("italy",),
       npcs=("caesar",), spawns=("legionary", "senate_guard"), bosses=("caesar",),
       unlock={"level": 8},
       style="columns", palette=("#2d0a1e", "#8c2f39", "#e0aa3e"), music="بوقِ برنجیِ لژیون"),
    _n("cuba", "کوبا", "Cuba", "فیدل و چه؛ باس دونفره‌ای که فازهایش را با هم عوض می‌کنند.",
       "آتش‌بانیِ ساحل هاوانا", ("portugal",),
       npcs=("fidel_castro", "che_guevara"), spawns=("cigar_sentine", "rum_raider"), bosses=("fidel_che",),
       unlock={"level": 9},
       style="ship", palette=("#10243e", "#1d6f77", "#ffcc5c"), music="رومبا و ترومپت"),
    _n("usa", "آمریکای Convergence", "Convergence America", "اوباما باسِ چندمرحله‌ای، ترامپ و معماهایش، زاکربرگِ مرموز، مستربیستِ ثروتمند و وستِ گرفتار قرارداد.",
       "آتش‌بانیِ بزرگراهِ خاطره", ("japan", "portugal"),
       npcs=("barack_obama", "donald_trump", "joe_biden", "zuckerberg", "mrbeast", "kanye_west", "charlie_kirk", "andrew_tate"),
       spawns=("highway_bandit", "neon_duelist"), bosses=("obama", "andrew_tate"),
       unlock={"level": 10},
       style="city", palette=("#0d0d26", "#3b2d6e", "#4cc9f0"), music="جازِ نیمه‌شبِ نئونی"),
]}

def get_country(country_id: str) -> CountryDef:
    try:
        return COUNTRIES[country_id]
    except KeyError:
        raise KeyError(f"unknown country {country_id!r}") from None


def neighbors_of(country_id: str) -> list[CountryDef]:
    return [COUNTRIES[n] for n in get_country(country_id).neighbors if n in COUNTRIES]
