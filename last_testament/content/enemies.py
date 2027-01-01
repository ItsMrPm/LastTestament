"""Enemy & boss registry — data-driven patterns/phases.

Combat design (souls-like, fair):
- Each enemy cycles through a fixed pattern list, so its next move is
  *learnable* («الگوی حمله را بشناس»). The telegraphed intent is shown
  before the player acts.
- Heavy patterns are best dodged, fast patterns are best guarded,
  feints (late boss phases) punish guessing — inspect them.
- Bosses switch pattern sets/text below an HP threshold (phases).
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class PatternDef:
    id: str
    name: str
    telegraph: str
    kind: str  # heavy | fast | normal | feint | dot | special
    damage_mult: float = 1.0
    guard_stamina_cost: int = 20
    status: tuple[str, int, int] | None = None  # (status_id, dps, turns)
    counter_hint: str = ""


@dataclass(frozen=True)
class PhaseDef:
    name: str
    hp_threshold: float = 1.0  # phase active while hp_fraction <= threshold (first match wins order below)
    dialogue: str = ""
    patterns: tuple[PatternDef, ...] = ()
    feint_chance: float = 0.0


@dataclass(frozen=True)
class EnemyDef:
    id: str
    name: str
    description: str
    kind: str  # enemy | miniboss | boss | final
    level: int
    max_hp: int
    attack: int
    defense: int
    xp: int
    currency: int
    country_id: str
    drops: tuple[tuple[str, float], ...] = ()  # (item_id, chance)
    flee_chance: float = 0.7
    patterns: tuple[PatternDef, ...] = ()
    phases: tuple[PhaseDef, ...] = ()
    ally_id: str | None = None  # e.g. Dio helps in the first boss fight

    @property
    def is_boss(self) -> bool:
        return self.kind in ("boss", "final", "miniboss")


def P(id, name, tel, kind="normal", mult=1.0, cost=20, status=None, hint=""):
    return PatternDef(id, name, tel, kind, mult, cost, status, hint or _hint(kind))


def _hint(kind):
    return {
        "heavy": "جاخالی بهترین انتخاب است؛ ضربه سنگین را با سپر نخور.",
        "fast": "دفاع کن؛ این ضربه‌ها تندند و جاخالی سخت می‌شود.",
        "feint": "اول «بررسی دشمن» کن؛ فریب می‌دهد.",
        "dot": "سریع تمامش کن یا آیتم ترمیم بزن؛ آسیبش مداوم است.",
        "special": "الگوی ویژه‌اش را از متن اخطار بخوان.",
    }.get(kind, "حمله کن، ریتم را نگه دار.")


def _std(name, id_):
    return (
        P(f"{id_}_slash", f"ضربه {name}", "دستش را برای یک ضربه تمیز بالا برد.", "normal", 1.0, 18),
        P(f"{id_}_heavy", f"ضربه سنگین {name}", "پایش را در خاک کاشت؛ این یکی سنگین است!", "heavy", 1.6, 35),
        P(f"{id_}_flurry", f"ضربه‌های تند {name}", "دست‌هایش تار شدند؛ پشت سر هم می‌آید!", "fast", 0.8, 15),
    )


def _e(id, name, desc, kind, lvl, hp, atk, dfn, xp, cur, country, drops=(), flee=0.7, ally=None):
    return EnemyDef(id, name, desc, kind, lvl, hp, atk, dfn, xp, cur, country,
                    tuple(drops), flee, _std(name, id), (), ally)


ENEMIES: dict[str, EnemyDef] = {}

def _add(e: EnemyDef):
    ENEMIES[e.id] = e


# ---------- regular spawns (two per country) ----------
for _args in [
    ("road_bandit", "راهزن جاده", "راهزنِ تازه‌کارِ ایران؛ بیشتر خالی‌بند است تا خطرناک.", "enemy", 1, 45, 6, 1, 30, 20, "persia", (("old_memory", 0.3),)),
    ("wild_dog", "سگ وحشی دشت", "سگ وحشی‌ای که عاشق تعقیب است.", "enemy", 1, 38, 7, 0, 25, 5, "persia", (("bread_meal", 0.2),)),
    ("temple_guard", "نگهبان معبد", "نگهبان ساکت معبد هند.", "enemy", 3, 80, 10, 3, 55, 35, "india", (("healing_tea", 0.25),)),
    ("sand_scorpion", "عقرب شن", "در شن‌ها پنهان می‌شود و نیشش می‌سوزاند.", "enemy", 3, 65, 11, 1, 50, 20, "india", (("old_memory", 0.3),)),
    ("caravan_raider", "غارتگر کاروان", "کاروان‌ها را در تاریکی تعقیب می‌کند.", "enemy", 3, 75, 11, 2, 55, 40, "arabia", (("old_memory", 0.35),)),
    ("dune_hound", "سگ تپه‌های شنی", "از باد هم تندتر می‌دود.", "enemy", 4, 70, 12, 1, 55, 15, "arabia", (("bread_meal", 0.2),)),
    ("pyramid_guard", "نگهبان هرم", "هزار سال است سر پست است؛ بازنشستگی ندارد.", "enemy", 4, 95, 12, 4, 65, 45, "egypt", (("old_memory", 0.4),)),
    ("river_serpent", "مار نیل", "در آبِ نیل می‌چرخد و منتظر می‌ماند.", "enemy", 5, 90, 13, 2, 70, 30, "egypt", (("healing_tea", 0.3),)),
    ("ronin_duelist", "رونین دوئل‌زن", "شمشیرزن بی‌استاد ژاپنِ نیما.", "enemy", 5, 100, 14, 3, 75, 50, "japan", (("traveler_sword", 0.15),)),
    ("paper_shikigami", "شیکیگامی کاغذی", "کاغذی که یاد گرفته بجنگد.", "enemy", 5, 70, 13, 1, 65, 25, "japan", (("old_memory", 0.3),)),
    ("meat_mafia_thug", "اوباش مافیای گوشت", "نوچه آریا کئوکسر؛ عاشق استیک و درگیری.", "enemy", 6, 120, 15, 4, 85, 60, "poland", (("bread_meal", 0.4),)),
    ("winter_wolf", "گرگ زمستان", "گرگ لهستانیِ سرد.", "enemy", 6, 105, 16, 2, 80, 30, "poland", (("old_memory", 0.3),)),
    ("opera_ghost", "شبح اپرا", "از باکس اپرا بیرون آمده و دلش تنگ است.", "enemy", 7, 110, 16, 3, 95, 55, "austria", (("healing_tea", 0.3),)),
    ("valve_knight", "شوالیه شیر", "نگهبان شیرهای بخار وین.", "enemy", 7, 130, 15, 6, 95, 60, "austria", (("steel_mail", 0.12),)),
    ("bakery_sentinel", "نگهبان شیرینی‌فروشی", "ورودی شیرینی‌فروشی را از دزدان محافظت می‌کند.", "enemy", 7, 115, 14, 5, 90, 45, "france", (("unsweetened_cookie", 0.5),)),
    ("roof_gargoyle", "گارگویل بام", "مجسمه‌ای که تصمیم گرفته پرواز کند.", "enemy", 8, 120, 17, 5, 100, 50, "france", (("old_memory", 0.35),)),
    ("gondolier_duelist", "دوئل‌زن گوندولار", "قایقرانِ شمشیرزن ونیز.", "enemy", 8, 125, 18, 4, 105, 65, "italy", (("davinci_potion", 0.3),)),
    ("marble_soldier", "سرباز مرمرین", "از موزه فرار کرده است.", "enemy", 8, 140, 17, 7, 105, 55, "italy", (("old_memory", 0.4),)),
    ("matador_acolyte", "شاگرد ماتادور", "در میدان اسپانیا تمرین می‌کند.", "enemy", 8, 130, 19, 4, 110, 70, "spain", (("bread_meal", 0.35),)),
    ("flamenco_blade", "تیغه فلامنکو", "با ریتم حمله می‌کند؛ ریتمش را بشکن.", "enemy", 9, 120, 20, 3, 115, 60, "spain", (("old_memory", 0.4),)),
    ("rebel_sailor", "ملوان شورشی", "یار رونالدو در بندر.", "enemy", 9, 140, 19, 5, 120, 70, "portugal", (("healing_tea", 0.35),)),
    ("sea_gull_knight", "شوالیه مرغ دریایی", "مرغی با شمشیر؛ بله، در این جهان ممکن است.", "enemy", 9, 115, 20, 3, 110, 55, "portugal", (("old_memory", 0.3),)),
    ("frost_berserk", "برسرک یخی", "از سرما نیرو می‌گیرد.", "enemy", 10, 170, 22, 6, 140, 90, "scandinavia", (("steel_mail", 0.2),)),
    ("ice_wolf", "گرگ یخی", "سکوتش از حمله‌اش سردتر است.", "enemy", 10, 150, 23, 4, 130, 60, "scandinavia", (("old_memory", 0.4),)),
    ("hoplite_spear", "نیزه‌زن هاپلیت", "سرباز یونانیِ منظم.", "enemy", 10, 165, 22, 7, 145, 85, "greece", (("traveler_sword", 0.2),)),
    ("oracle_wraith", "سایه پیشگو", "پیشگویی‌هایش وسط مبارزه عوض می‌شود.", "enemy", 11, 150, 24, 4, 150, 70, "greece", (("davinci_potion", 0.3),)),
    ("legionary", "لژیونر", "نظم رومی، ضربه رومی.", "enemy", 11, 180, 23, 8, 155, 95, "rome", (("steel_mail", 0.25),)),
    ("senate_guard", "نگهبان سنا", "کم حرف، دقیق، وفادار به سزار.", "enemy", 11, 170, 24, 7, 150, 85, "rome", (("old_memory", 0.4),)),
    ("cigar_sentine", "نگهبان سیگاربرگ", "در مزرعه‌های کوبا کشیک می‌دهد.", "enemy", 12, 190, 25, 6, 170, 110, "cuba", (("healing_tea", 0.4),)),
    ("rum_raider", "غارتگر رام", "دریانورد شادِ خطرناک.", "enemy", 12, 175, 26, 5, 165, 100, "cuba", (("dio_anthem", 0.25),)),
    ("highway_bandit", "راهزن بزرگراه", "در بزرگراه خاطره آمریکا کمین می‌کند.", "enemy", 13, 210, 27, 7, 190, 130, "usa", (("old_memory", 0.5),)),
    ("neon_duelist", "دوئل‌زن نئونی", "زیر نورهای شهر می‌جنگد.", "enemy", 13, 195, 28, 6, 185, 120, "usa", (("tesla_rifle", 0.12),)),
]:
    _add(_e(*_args))

# ---------- bosses ----------
def _boss(id, name, desc, kind, lvl, hp, atk, dfn, xp, cur, country, patterns, phases=(), drops=(), flee=0.1, ally=None):
    _add(EnemyDef(id, name, desc, kind, lvl, hp, atk, dfn, xp, cur, country,
                  tuple(drops), flee, tuple(patterns), tuple(phases), ally))

_boss("jesus_first", "عیسی — اولین باس", "اولین آزمونِ وصیت‌نامه: بر آب راه می‌رود، نان زیاد می‌کند و دیو از آسمان هورن می‌زند تا همراهت باشد. لحن: طنزِ محترمانه.", "boss",
      1, 110, 8, 2, 120, 80, "persia",
      patterns=[
          P("water_walk", "گام بر آب", "بر سطح آبِ حوضچه گام برداشت؛ موج‌ها کنار رفتند.", "normal", 1.0, 20),
          P("bread_rain", "باران نان", "دست‌هایش را گشود؛ نان‌ها مثل تگرگ فرود آمدند!", "fast", 0.9, 18),
          P("calm_wave", "موج آرامش", "دریاچه آرام شد... و بعد موج برگشت.", "heavy", 1.5, 35),
      ],
      phases=(PhaseDef("فاز دوم: موعظه", 0.5, "عیسی: «یک مبارزه دیگر؟ خیلی خب، این یکی را دوست دارم.»", (
          P("bread_rain2", "باران نانِ دوبرابر", "این بار نان‌ها شعله‌های کوچک داشتند!", "fast", 1.0, 20),
          P("water_heavy", "موج سنگین", "آب زیر پاهایت بالا آمد.", "heavy", 1.7, 40),
      )),),
      drops=(("bread_meal", 1.0), ("dio_anthem", 0.5)), ally="dio")

_boss("buddha", "بودا — مینی‌باس", "مینی‌باسِ سکوت. آرام‌تر بزن تا نرمی‌اش خسته شود.", "miniboss",
      4, 150, 12, 4, 140, 90, "india",
      patterns=[
          P("palm_push", "هل دادن کف‌دست", "کف دستش را آرام جلو آورد.", "normal", 1.0, 20),
          P("stillness", "سکون سنگین", "چنان بی‌حرکت ماند که نوبتت را هم گرفت؛ بعد ضربه زد.", "heavy", 1.6, 35),
          P("lotus_strike", "ضربه نیلوفر", "گلبرگ‌ها تیز شدند و چرخیدند — تند!", "fast", 0.85, 16),
      ],
      drops=(("healing_tea", 0.8),), flee=0.35)

_boss("bach", "باخ — باس فوگ", "فوگش را باید مثل الگوی حمله یاد بگیری: تم، پاسخ، تمِ وارونه.", "boss",
      7, 260, 17, 5, 260, 160, "austria",
      patterns=[
          P("fugue_theme", "تم اصلی فوگ", "باخ تم را نواخت؛ الگو از این‌جا شروع می‌شود.", "normal", 1.0, 20),
          P("fugue_answer", "پاسخ فوگ", "پاسخ، دقیقاً نیم‌ضرب دیرتر آمد ولی سنگین‌تر بود.", "heavy", 1.6, 38),
          P("fugue_run", "فرار نت‌ها", "نت‌ها مثل باران فرم گرفتند — تند و پشت سر هم!", "fast", 0.9, 16),
      ],
      phases=(PhaseDef("فاز دوم: وارونگی", 0.5, "باخ: «حالا تم را وارونه می‌نوازم. تو هم ریتمت را وارونه کن.»", (
          P("inv_theme", "تم وارونه", "تم برعکس شد؛ جای جاخالی و دفاع عوض می‌شود.", "fast", 1.0, 20),
          P("inv_heavy", "ضربه وارونه سنگین", "این بار حمله سنگین، از پشت نت‌ها آمد.", "heavy", 1.8, 40),
      ), feint_chance=0.15),),
      drops=(("synth_keyboard", 1.0), ("beethoven_synth_blade", 0.25)))

_boss("ebi", "ابی — باس مأموریت فرعی", "صدایی که دیوارها را می‌لرزاند؛ فقط در سکوتِ بین نت‌ها می‌شود نزدیک شد.", "boss",
      6, 240, 16, 4, 240, 150, "persia",
      patterns=[
          P("high_note", "نت بلند", "نفسی عمیق کشید... این یکی بلند است!", "heavy", 1.5, 35),
          P("echo_wave", "موج پژواک", "صدایش کوبید و برگشت، کوبید و برگشت.", "normal", 1.1, 22),
          P("whisper_cut", "برش زمزمه", "زمزمه‌اش مثل تیغ بود — سریع و بی‌صدا.", "fast", 0.9, 16),
      ],
      drops=(("dio_anthem", 0.6),))

_boss("hawking", "استیون هاوکینگ — حاکم شهر زمان", "دوست دوران کودکی امید دانا که با ماشین زمان شهری را گرفته است. بدی‌اش از استبداد و ماشین زمانش می‌آید — و فقط از همان.", "boss",
      9, 340, 20, 6, 380, 260, "persia",
      patterns=[
          P("time_slow", "کند کردن زمان", "ساعت‌ها کند شدند؛ ضربت بعدی سنگین می‌آید.", "heavy", 1.6, 35),
          P("gravity_well", "چاه گرانش", "همه‌چیز به یک نقطه کشیده شد؛ تو هم.", "normal", 1.2, 25, status=("bleed", 4, 3)),
          P("paradox_shot", "گلوله پارادوکس", "از آینده به تو شلیک کرد؛ سریع آمد، از پشت!", "fast", 0.95, 18),
      ],
      phases=(PhaseDef("فاز دوم: خط زمانی شکسته", 0.45, "هاوکینگ: «این خط زمانی را من ساختم. حالا هر دویمان در آن گیر کرده‌ایم.»", (
          P("loop_strike", "ضربه حلقه‌ای", "حمله‌اش را قبلاً دیده‌ای... یا داری دوباره می‌بینیش؟", "feint", 1.3, 30),
          P("singularity", "تکینگی", "همه قوانین شکست؛ این سنگین‌ترین ضربه است.", "heavy", 2.0, 45),
      ), feint_chance=0.25),),
      drops=(("einstein_cane", 0.3), ("old_memory", 1.0)))

_boss("mossadegh_dracula", "مصدق — دراکولا", "دراکولای قانون اساسی: شب‌ها بیدار است تا تبصره‌ها را با دندان مهر کند.", "boss",
      9, 320, 19, 5, 360, 240, "austria",
      patterns=[
          P("fang_bite", "گاز نیش", "نیش‌هایش برق زدند؛ حمله گاز است.", "normal", 1.1, 22, status=("bleed", 3, 3)),
          P("mist_form", "فرم مه", "در مه حل شد؛ جاخالی سخت است، دفاع بهتر است.", "fast", 0.95, 18),
          P("castle_call", "فراخوان قلعه", "از برج‌ها خفاش‌ها ریختند — سنگین و گروهی!", "heavy", 1.7, 38),
      ],
      phases=(PhaseDef("فاز دوم: سپیده‌دم قانون", 0.5, "مصدق: «حتی دراکولا هم باید قانون اساسی را امضا کند.»", (
          P("dawn_fang", "نیش سپیده", "نورش کم شد اما نیشش تیزتر.", "feint", 1.4, 30),
          P("seal_strike", "ضربه مُهر", "مُهر قلعه را مثل پتک فرود آورد.", "heavy", 1.9, 42),
      ), feint_chance=0.2),),
      drops=(("faith_robe", 0.35), ("healing_tea", 0.8)))

_boss("alexander", "الکساندر کبیر", "هنوز افق بعدی می‌خواهد؛ افق بعدی تویی. نیزه‌اش ریتمِ لژیون دارد.", "boss",
      10, 400, 22, 7, 450, 320, "greece",
      patterns=[
          P("spear_thrust", "نیزه‌زن", "نیزه‌اش مستقیم آمد.", "normal", 1.1, 22),
          P("phalanx_wall", "دیوار فالانکس", "صف نیزه‌ها جلو آمد؛ این سنگین است.", "heavy", 1.7, 40),
          P("charge", "یورش", "با اسبش تاخت؛ سریع و وحشی!", "fast", 1.0, 18),
      ],
      phases=(PhaseDef("فاز دوم: افقِ بی‌انتها", 0.5, "الکساندر: «افق بعدی کجاست؟» — «همین‌جاست.»", (
          P("spear_rain", "باران نیزه", "نیزه‌ها از حتی از آسمانِ افق آمدند.", "feint", 1.5, 32),
          P("final_charge", "یورش نهایی", "آخرین یورشش؛ جاخالی کن یا تمام.", "heavy", 2.0, 45),
      ), feint_chance=0.2),),
      drops=(("traveler_sword", 0.6), ("old_memory", 1.0)))

_boss("caesar", "ژولیوس سزار", "حتی در بازی به سنا اعتماد ندارد. حمله‌هایش را با نظمِ لژیون می‌چیند — و تو باید نظمش را بشکنی.", "boss",
      11, 430, 23, 8, 500, 360, "rome",
      patterns=[
          P("legion_step", "گام لژیون", "لژیون یک قدم جلو؛ ضربه هماهنگ.", "normal", 1.1, 22),
          P("senate_trap", "تله سنا", "لبخند زد و دور تا دورت را گرفتند — سنگین!", "heavy", 1.8, 40),
          P("rapid_orders", "فرمان‌های تند", "فرمان پشت فرمان؛ تند و بی‌وقفه.", "fast", 0.95, 18),
      ],
      phases=(PhaseDef("فاز دوم: ایدهای مارس", 0.45, "سزار: «تو هم؟» — بله، حتی تو. این فاز فریب دارد.", (
          P("dagger_feint", "خنجر فریب", "خنجری که دیدی واقعی نبود؛ دومی واقعی است.", "feint", 1.5, 32),
          P("eagle_fall", "سقوط عقاب", "نشان عقاب روم مثل پتک فرود آمد.", "heavy", 2.0, 45),
      ), feint_chance=0.3),),
      drops=(("steel_mail", 0.5), ("old_memory", 1.0)))

_boss("george_bush", "جورج بوش — امپراطور اسکاندیناوی", "امپراطور عصبانیِ سرما؛ هر چه سردتر، عصبانی‌تر.", "boss",
      10, 420, 23, 7, 470, 340, "scandinavia",
      patterns=[
          P("frost_shout", "فریاد یخی", "فریادش مهِ یخ ساخت؛ ضربه سنگین است.", "heavy", 1.7, 40),
          P("ice_axe", "تبر یخی", "تبرش چرخید و آمد.", "normal", 1.15, 24),
          P("snow_flurry", "بوران برف", "بوران؛ تند و کورکننده.", "fast", 0.9, 18),
      ],
      drops=(("newton_plate", 0.3), ("healing_tea", 0.8)))

_boss("fidel_che", "فیدل و چه — باس دونفره", "باس دونفره با رابطه‌ای عاطفی در نسخه تخیلی بازی: فیدل حرف می‌زند، چه حمله می‌کند؛ فازها دست‌به‌دست می‌شوند.", "boss",
      12, 520, 24, 8, 600, 450, "cuba",
      patterns=[
          P("fidel_speech", "سخنرانی فیدل", "فیدل شروع به سخنرانی کرد؛ اواسطش چه حمله کرد!", "normal", 1.15, 24),
          P("che_charge", "یورش چه", "چه با موتورش تاخت — سنگین و سریع.", "heavy", 1.7, 40),
          P("duo_combo", "ترکیب دونفره", "حمله‌شان را با هم هماهنگ کردند؛ پشت سر هم!", "fast", 1.0, 20),
      ],
      phases=(PhaseDef("فاز دوم: داستان عاشقانه", 0.5, "فیدل و چه با هم تصمیم گرفتند بجنگند؛ قلب‌شان یک ریتم دارد و ضربه‌شان دوتاست.", (
          P("heart_combo", "ترکیب قلب", "هم‌زمان حمله کردند؛ دفاع کن، جاخالیِ تکی کافی نیست.", "feint", 1.6, 34),
          P("revolution_final", "انقلاب نهایی", "آخرین سخنرانی؛ آخرین یورش.", "heavy", 2.0, 45),
      ), feint_chance=0.2),),
      drops=(("tesla_rifle", 0.3), ("dio_anthem", 0.8)))

_boss("obama", "باراک اوباما — باس چندمرحله‌ای", "در فاز اول رئیس‌جمهورِ باس است؛ در فاز دوم، چهره واقعی‌اش در جهان فانتزی بازی آشکار می‌شود. این یک پیچشِ داستانیِ درون بازی است.", "boss",
      13, 560, 25, 8, 650, 500, "usa",
      patterns=[
          P("presidential_address", "نطق ریاست‌جمهوری", "نطقش را شروع کرد؛ کلماتش مثل ضربه فرود آمدند.", "normal", 1.1, 24),
          P("drone_strike", "حمله پهپادی", "از آسمان سیگنال گرفت؛ سنگین است، جاخالی کن!", "heavy", 1.8, 42),
          P("news_cycle", "چرخه خبر", "حمله‌ها مثل تیترهای خبری پشت سر هم آمدند.", "fast", 1.0, 20),
      ],
      phases=(PhaseDef("فاز دوم: چهره واقعی", 0.5, "در جهان فانتزی بازی، اوباما همان اسامه بوده است؛ نقابش افتاد و باس عوض شد. حالا الگو فریب‌کارانه‌تر است.", (
          P("hidden_strike", "ضربه پنهان", "از تاریکی ضربه زد؛ اول بررسی کن، بعد دفاع.", "feint", 1.6, 34),
          P("cave_assault", "یورش غار", "از دل تاریکی یورش آورد — سنگین‌ترین ضربه‌اش.", "heavy", 2.1, 48),
          P("shadow_flurry", "بوران سایه", "سایه‌ها حمله کردند؛ تند و بی‌رحم.", "fast", 1.1, 20),
      ), feint_chance=0.35),),
      drops=(("freud_mirror_blade", 0.35), ("old_memory", 1.0)))

_boss("andrew_tate", "اندرو تیت — مینی‌باس", "مینی‌باس زن‌ستیز؛ در بازی با همکاری زنان و با پیامدهای رفتارش شکست می‌خورد. پیروزی از عقل جمعی می‌آید.", "miniboss",
      12, 380, 22, 6, 420, 300, "usa",
      patterns=[
          P("brag_shout", "خودستایی پرسر و صدا", "بلند بلند حرف زد؛ ضربه‌اش هم بلند بود.", "normal", 1.1, 24),
          P("bully_rush", "یورش قلدر", "مثل قلدرها هجوم آورد — سنگین و بی‌فکر.", "heavy", 1.7, 40),
          P("ego_flurry", "بوران ایگو", "غرورهایش را مثل مشت پرت کرد؛ تند!", "fast", 1.0, 20),
      ],
      phases=(PhaseDef("فاز دوم: روبه‌رو شدن با پیامدها", 0.4, "با عقل جمعی عقب رانده شد؛ حالا با پیامدهای رفتار خودش در داستان روبه‌رو می‌شود.", (
          P("consequence_hit", "ضربه پیامد", "پیامدهای کارهایش برگشتند؛ این بار نمی‌تواند فرار کند.", "feint", 1.5, 34),
          P("final_ego", "ایگوی آخر", "آخرین تلاشش برای بلند حرف زدن.", "heavy", 1.9, 44),
      ), feint_chance=0.2),),
      drops=(("old_memory", 1.0),), flee=0.2)

_boss("omid_dana", "امید دانا — دشمن نهایی", "هدف نهایی بازیکن؛ کسی که شاهزاده را گروگان گرفته و وصیت‌نامه را دزدیده. همه فازهای بازی در مبارزه با او جمع شده‌اند.", "final",
      15, 750, 28, 10, 1200, 1000, "persia",
      patterns=[
          P("testament_shred", "پاره‌کردن وصیت‌نامه", "صفحه‌ای از وصیت‌نامه را پاره کرد؛ کلمات مثل تیغ پریدند.", "normal", 1.2, 26),
          P("court_laugh", "خنده دربار", "دلقکش خندید و او از خنده نیرو گرفت؛ ضربه سنگین است!", "heavy", 1.8, 42),
          P("hostage_threat", "تهدید گروگان", "شاهزاده را سپر کرد؛ حمله‌ات را بی‌فکر نکن.", "fast", 1.0, 20),
      ],
      phases=(
          PhaseDef("فاز دوم: وصیت‌نامهٔ دوم", 0.6, "امید دانا: «وصیت‌نامه واقعی دست من است.» — نامجو دلقکش اولین بار جدی نگاهت کرد.", (
              P("false_page", "صفحه جعلی", "صفحه‌ای جعلی پرت کرد؛ واقعی‌اش از پشت آمد.", "feint", 1.6, 34),
              P("court_order", "فرمان دربار", "فرمان حمله صادر شد؛ همه‌جانبه و سنگین.", "heavy", 2.0, 45),
          ), feint_chance=0.3),
          PhaseDef("فاز نهایی: آخرین آرمین", 0.25, "آرمین نوابی وارد شد تا نجات شاهزاده را از تو بدزدد؛ امید میان دو رقیب گیر کرد. حالا تو انتخاب آخر را می‌کنی.", (
              P("double_cross", "دوبرزنی", "امید و آرمین هر دو حمله کردند؛ الگوها یکی نیستند.", "feint", 1.8, 38),
              P("final_testament", "وصیت‌نامه نهایی", "آخرین برگه را بلند کرد؛ این ضربه، سنگین‌ترینِ بازی است.", "heavy", 2.3, 50),
          ), feint_chance=0.35),
      ),
      drops=(("testament_key", 1.0), ("freud_mirror_blade", 0.5), ("dio_anthem", 1.0)))

# Genghis is a story interaction (sleeping), not a fight: waking him ends
# his arc in the fiction. Kept in the registry for data completeness.
_boss("genghis_sleeping", "چنگیز خان — خوابیده", "همیشه خواب است. اگر بیدارش کنی در داستان شکست می‌خورد و می‌میرد؛ بازی این انتخاب را به خودت می‌سپارد.", "enemy",
      99, 1, 0, 0, 0, 0, "japan",
      patterns=(P("snore", "خرخر", "چنگیز خواب است. خرخرش ریتم دارد — همین.", "normal", 0.0, 0),),
      drops=(), flee=1.0)


def get_enemy(enemy_id: str) -> EnemyDef:
    try:
        return ENEMIES[enemy_id]
    except KeyError:
        raise KeyError(f"unknown enemy {enemy_id!r}") from None


def spawns_for(country_id: str) -> list[EnemyDef]:
    return [e for e in ENEMIES.values() if e.country_id == country_id and e.kind == "enemy" and e.id != "genghis_sleeping"]
