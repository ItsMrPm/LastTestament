"""Quest definitions + dialogue scenes (pure data).

Step kinds understood by game.engine.GameService:
  talk(char_id) | travel(country_id) | battle(enemy_id) | choice(options)
  train(stat) | rest | collect(item_id, qty)
Choice options: (option_id, label_fa, score:int)
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class StepDef:
    kind: str
    target: str = ""
    text: str = ""
    options: tuple[tuple[str, str, int], ...] = ()
    qty: int = 1


@dataclass(frozen=True)
class QuestDef:
    id: str
    title: str
    giver_id: str
    kind: str  # main | side
    description: str
    steps: tuple[StepDef, ...]
    reward_xp: int = 0
    reward_currency: int = 0
    reward_items: tuple[str, ...] = ()
    achievement: str | None = None

    def __post_init__(self):
        # Guard against single-step quests written as (S(...)) instead of (S(...),)
        if isinstance(self.steps, StepDef):
            object.__setattr__(self, "steps", (self.steps,))


def S(kind, target="", text="", options=(), qty=1):
    return StepDef(kind, target, text, tuple(options), qty)


QUESTS: dict[str, QuestDef] = {q.id: q for q in [
    # ---------------- MAIN ----------------
    QuestDef("main_prologue", "وصیت‌نامه", "hichkas", "main",
             "هیچکس، پدر معنوی‌ات، وصیت‌نامه را به دستت می‌دهد و از Convergence می‌گوید.",
             (S("talk", "hichkas", "با هیچکس صحبت کن."),
              S("rest", "", "در آتش‌بانی استراحت کن تا سفر آغاز شود.")),
             reward_xp=40, reward_currency=30, reward_items=("bread_meal",)),
    QuestDef("main_first_boss", "اولین باس: عیسی", "dio", "main",
             "اولین باس بازی. دیو کنارت می‌جنگد؛ هورن‌هایش را حدس نزن، ازشان استفاده کن.",
             (S("talk", "dio", "با دیو صحبت کن؛ او در مبارزه اول همراهت است."),
              S("battle", "jesus_first", "عیسی را شکست بده.")),
             reward_xp=120, reward_currency=80, reward_items=("dio_anthem",), achievement="first_boss"),
    QuestDef("main_sea_passage", "عبور از دریا", "moses", "main",
             "مأموریت موسی را انجام بده تا اجازه عبور از دریای مهم را بگیری و نامه عبور بگیری.",
             (S("talk", "moses", "پیش موسی برو؛ در مصر منتظرت است."),
              S("battle", "river_serpent", "مار نیل را کنار بزن تا ساحل امن شود."),
              S("talk", "moses", "نامه عبور را از موسی بگیر.")),
             reward_xp=150, reward_currency=100, reward_items=("letter_of_passage",), achievement="sea_open"),
    QuestDef("main_europe_war", "جنگ بزرگ اروپا و ژاپن", "nima_shirpour", "main",
             "نیما شیرپور چنگیز خان را برکنار کرد و از لهستان به اروپا حمله می‌کند. تو مجبور نیستی به هیچ طرف بپیوندی: اروپا، ژاپن، صلح یا بی‌طرفی — انتخاب با توست و جهان بازی جوابش را می‌دهد.",
             (S("talk", "nima_shirpour", "با نیما صحبت کن؛ از نقشه‌اش بشنو."),
              S("talk", "genghis_khan", "چنگیزِ خوابیده را ببین. بیدارش می‌کنی یا می‌گذاری تاریخ خواب بماند؟ (این انتخاب در دیالوگ ثبت می‌شود)"),
              S("choice", "", "در جنگ اروپا چه موضعی می‌گیری؟", options=(
                  ("support_europe", "از اروپا دفاع کن", 0),
                  ("support_japan", "از ژاپنِ نیما حمایت کن", 0),
                  ("work_for_peace", "برای صلح میانجی‌گری کن", 0),
                  ("stay_neutral", "بی‌طرف بمان", 0),
              ))),
             reward_xp=200, reward_currency=150, achievement="war_stance"),
    QuestDef("main_rescue_prince", "نجات شاهزاده", "armin_navabi", "main",
             "خط اصلی: شاهزاده رضا پهلوی دست امید دانا گروگان است. آرمین نوابی هم دشمن شماره یک امید داناست و هم رقیب تو. در قلعه امید تصمیم آخر با توست.",
             (S("talk", "armin_navabi", "با آرمین صحبت کن؛ رقیبت، متحدِ موقتت."),
              S("talk", "mohsen_namjoo", "دلقک دربار، محسن نامجو، شاید رازی لو بدهد."),
              S("battle", "omid_dana", "امید دانا را شکست بده و شاهزاده را نجات بده.")),
             reward_xp=500, reward_currency=400, reward_items=("testament_key",), achievement="rescued_prince"),
    # ---------------- SIDE ----------------
    QuestDef("side_sandy", "شیرینی بدون شکر", "sandy", "side",
             "سندی و سگش در شیرینی‌فروشی لینکلن در پاریس. شوخی آغاز است؛ عمقِ داستان سندی پایانش.",
             (S("talk", "abraham_lincoln", "صحنه شیرینی‌فروشی لینکلن را ببین."),
              S("talk", "sandy", "با سندی صحبت کن؛ چرا شیرینی بدون شکر می‌خواست؟"),
              S("collect", "unsweetened_cookie", "یک شیرینی بدون شکر برای سندی ببر (از نگهبان شیرینی‌فروشی پاریس به دست می‌آید).", qty=1)),
             reward_xp=110, reward_currency=70, achievement="sandy_truth"),
    QuestDef("side_make_him_laugh", "او را بخندان", "ruhollah_khomeini", "side",
             "روح‌الله خمینی همیشه اخمو است. سه شوخی بگو؛ شاید یکی کار کند.",
             (S("choice", "", "یک شوخی انتخاب کن:", options=(
                 ("joke_cat", "«چرا گربه لپ‌تاپ را دوست ندارد؟ چون ماوسش را از دست داد!»", 1),
                 ("joke_book", "«کتاب‌ها چرا غمگین شدند؟ برای اینکه پر از برگ‌های افتاده بودند.»", 0),
                 ("joke_dio", "«دیو گفت چرا همیشه هورن می‌زنی؟ گفت چون اخبار بد را باید بلند گفت.»", 1),
              )),
              S("choice", "", "دوباره تلاش کن — این بار جدی‌تر (طنزتر):", options=(
                 ("joke_self", "«من آمدم تو را بخندانم، نه اینکه خودم اخمو شوم؛ ولی تقریباً دارم موفق می‌شوم.»", 1),
                 ("joke_silence", "سکوت کن؛ شاید سکوت بلندتر از شوخی باشد.", 0),
              ))),
             reward_xp=80, reward_currency=50, achievement="made_him_smile"),
    QuestDef("side_never_found", "مجتبیِ همیشه غایب", "mojtaba_khamenei", "side",
             "مجتبی خامنه‌ای همیشه غایب است. در کشورهای مختلف سراغش را بگیر؛ پیدایش نمی‌کنی — و همین داستان است.",
             (S("talk", "mojtaba_khamenei", "سراغ مجتبی را بگیر... (هر کشور، یک صندلی خالی)"),),
             reward_xp=30, reward_currency=20, achievement="never_found"),
    QuestDef("side_reza_shah_city", "شهری که هاوکینگ گرفت", "reza_shah", "side",
             "به رضا شاه کمک کن شهر را از حاکم مستبدِ ماشینِ زمان، استیون هاوکینگِ نسخه تخیلی بازی، پس بگیرد.",
             (S("talk", "reza_shah", "با رضا شاه صحبت کن."),
              S("battle", "hawking", "استیون هاوکینگِ حاکم شهر زمان را شکست بده.")),
             reward_xp=220, reward_currency=160, achievement="city_freed"),
    QuestDef("side_trainers", "مدرسان افسانه‌ای", "tesla", "side",
             "تسلا قدرت، نیوتن دفاع، انیشتین هوش و زرتشت ایمان را آموزش می‌دهند. هر کدام را در شهر خودش پیدا کن و آموزش بگیر.",
             (S("train", "strength", "از تسلا آموزش تهاجمی بگیر."),
              S("train", "defense", "از نیوتن آموزش دفاعی بگیر."),
              S("train", "intellect", "از انیشتین آموزش هوش بگیر."),
              S("train", "faith", "از زرتشت آموزش ایمان بگیر.")),
             reward_xp=120, reward_currency=60, achievement="well_trained"),
    QuestDef("side_trump_bet", "معمای ترامپ و شرط‌بندی خیالی", "donald_trump", "side",
             "مرحله معمایی بر اساس جملات عجیب ترامپ + رقابت شرط‌بندیِ صرفاً خیالی با سکه خاطره (هیچ پول واقعی‌ای در کار نیست).",
             (S("choice", "", "ترامپ می‌گوید: «من بهترین حدس‌زن تاریخم، همه می‌گویند». حدس بزن کدام جمله واقعیِ عجیبِ اوست؟", options=(
                 ("q_wall", "«ما دیوار بزرگی می‌سازیم، خیلی بزرگ!»", 1),
                 ("q_moon", "«ماه از زمین ساخته شده، می‌دانم چون نگاه کردم.»", 0),
                 ("q_bigly", "«این معامله خیلی بزرگلی (bigly) است.»", 1),
              ))),
             reward_xp=70, reward_currency=90, achievement="bigly_winner"),
    QuestDef("side_beethoven_synth", "سینتی‌سایزر بتهوون", "beethoven", "side",
             "بتهوون با سینتی‌سایزر موسیقی مدرن اجرا می‌کند؛ برای اجرای بعدی‌اش کیبورد لازم دارد. باخِ فوگ‌نویس هم در همان سالن کمین کرده.",
             (S("battle", "bach", "باخ را شکست بده و کیبورد سینتی‌سایزر را بردار."),
              S("talk", "beethoven", "کیبورد را به بتهوون بده.")),
             reward_xp=180, reward_currency=120, reward_items=("synth_keyboard",), achievement="synth_hero"),
    QuestDef("side_davinci_potions", "سه معجون داوینچی", "davinci", "side",
             "داوینچی سه معجون می‌دهد و باید میانشان انتخاب کنی. هر سه «امتحان شده‌اند»؛ اما فقط خودش می‌داند کدام.",
             (S("choice", "", "کدام معجون را می‌نوشی؟", options=(
                 ("potion_red", "معجون قرمز — بوی توت‌فرنگی و ریسک", 0),
                 ("potion_blue", "معجون آبی — بوی دریا و آرامش", 0),
                 ("potion_green", "معجون سبز — بوی لابراتوار و کنجکاوی", 0),
              ))),
             reward_xp=60, reward_currency=40),
    QuestDef("side_reading_with_muhammad", "همراهی در آموختن خواندن", "muhammad", "side",
             "مأموریتی محترمانه و آموزشی: به محمد در آموختن خواندن و نوشتن کمک کن تا جبرئیل قرآن را بر او نازل کند. صحنه‌ها نمادین‌اند (نور، غار، کتاب) و هیچ تصویری از ایشان کشیده نمی‌شود.",
             (S("talk", "muhammad", "در غارِ نور با محمد صحبت کن (صحنه نمادین)."),
              S("collect", "old_memory", "حروفِ کهنه را از خاطره‌های جاده جمع کن و نزد او ببر.", qty=3),
              S("talk", "muhammad", "اولین واژه‌ای را که خواند با هم مرور کنید.")),
             reward_xp=160, reward_currency=80, achievement="first_word"),
    QuestDef("side_praise_contest", "مسابقه مدح", "imam_ali", "side",
             "با امام علی رقابت کن: چه کسی بهتر می‌تواند از محمد تعریف و تمجید کند؟ امام حسین با سپر کودکانه‌اش داورِ نمادین مسابقه است (بدون نمایش آسیب).",
             (S("choice", "", "مدح خودت را انتخاب کن:", options=(
                 ("praise_poor", "«او بهترین است.» (کوتاه)", 1),
                 ("praise_poem", "«نامش در باد می‌وزد و باد هم ادب می‌کند.»", 3),
                 ("praise_rhyme", "«اگر مدح، درخت بود، او باغ بود.»", 2),
              ))),
             reward_xp=70, reward_currency=50, achievement="best_praise"),
    QuestDef("side_andrew_tate", "عقل جمعی", "andrew_tate", "side",
             "مینی‌باس زن‌ستیز: با همکاری زنان او را شکست بده؛ پایان مبارزه، روبه‌رو شدن با پیامدهای رفتارش است.",
             (S("talk", "andrew_tate", "حرف‌هایش را بشنو (لازم نیست باور کنی)."),
              S("battle", "andrew_tate", "با همکاری جمعی شکستش بده.")),
             reward_xp=190, reward_currency=140, achievement="collective_mind"),
    QuestDef("side_charlie_biden", "درگیریِ خیالی چارلی و بایدن", "charlie_kirk", "side",
             "در خط داستانیِ خیالیِ بازی، چارلی کرک با جو بایدنِ راهزنِ خواب‌آلود درگیر می‌شود و چارلی از داستان کنار می‌رود تا فصل تازه‌ای شروع شود. این صرفاً یک خروج داستانی در جهان تخیلی بازی است.",
             (S("talk", "charlie_kirk", "چارلی را ببین."),
              S("talk", "joe_biden", "بایدنِ خواب‌آلود وسط حرف خوابش برد.")),
             reward_xp=70, reward_currency=50, achievement="side_story_moved_on"),
    QuestDef("side_freddie_concert", "کنسرت فردی مرکوری", "freddie_mercury", "side",
             "وارد کنسرت فردی مرکوری شو و با شوخی عجیبش درباره شخصیت صحنه‌ای‌اش مواجه شو.",
             (S("talk", "freddie_mercury", "به کنسرت برو و شوخی صحنه‌ای او را بشنو.")),
             reward_xp=65, reward_currency=45, achievement="concert_guest"),
    QuestDef("side_yaghmaei_guitar", "گیتار گمشده یغمایی", "kourosh_yaghmaei", "side",
             "کوروش یغمایی گیتارش را گم کرده؛ ابی با صدای بلندترش راه را بسته. اول ابی، بعد گیتار، بعد اجرا.",
             (S("battle", "ebi", "ابی را شکست بده."),
              S("talk", "kourosh_yaghmaei", "گیتار را پس بده و اجرا را ببین.")),
             reward_xp=150, reward_currency=90, achievement="lost_guitar_found"),
    QuestDef("side_farshid_quake", "زلزله نمایشی فرشید", "farshid", "side",
             "فرشید مشعرپور مرتاض هندی زلزله‌های نمایشی امن می‌سازد؛ حسین شهیدیِ تازه‌پروفسور می‌خواهد پدیده را اندازه بگیرد. تو فقط شاهدِ لرزش باش.",
             (S("talk", "farshid", "پیش فرشید برو."),
              S("talk", "hossein_shahidi", "گزارش حسین شهیدی را بشنو.")),
             reward_xp=60, reward_currency=40),
    QuestDef("side_geometry_link", "هندسه اتصال", "damon_barzo", "side",
             "دامون برزو، دانشمند هندسه فرانسوی، ارتباط بین بازیکنان را برقرار می‌کند؛ شبکه گروهی بازی از او شروع می‌شود.",
             (S("talk", "damon_barzo", "نقشه هندسی دامون را ببین.")),
             reward_xp=50, reward_currency=30, achievement="connected"),
    QuestDef("side_freud_items", "خواب‌های فروید", "freud", "side",
             "فروید آیتم‌های جادویی ارزشمند می‌دهد؛ به شرطی که خواب دیشبت را برایش تعریف کنی.",
             (S("talk", "freud", "خوابت را برای فروید تعریف کن.")),
             reward_xp=55, reward_currency=35, reward_items=("old_memory",)),
    QuestDef("side_kanye_contract", "قرارداد کهنه وست", "kanye_west", "side",
             "کانیه وست در جهان بازی برده یک قرارداد کهنه موسیقی است؛ بند آزادی‌اش را پیدا کن و آزادش کن.",
             (S("talk", "kanye_west", "قرارداد را با او بخوان.")),
             reward_xp=60, reward_currency=40, achievement="contract_broken"),
    QuestDef("side_zuckerberg_trust", "اعتماد به زاکربرگ؟", "zuckerberg", "side",
             "مارک زاکربرگ مرموز است. اطلاعاتی می‌دهد؛ اعتماد می‌کنی؟ داستان خودش جواب را بعداً می‌دهد.",
             (S("choice", "", "زاکربرگ می‌گوید «می‌دانم امید دانا کجاست». اعتماد می‌کنی؟", options=(
                 ("trust_him", "اعتماد کن و سرنخ را بگیر", 1),
                 ("dont_trust", "اعتماد نکن؛ خودت بررسی کن", 1),
              ))),
             reward_xp=50, reward_currency=30),
    QuestDef("side_ali_daei_trade", "معامله علی دایی", "ali_daei", "side",
             "علی دایی، تاجر ایرانی، بهترین معامله‌اش را به تو پیشنهاد می‌دهد: خاطره‌ای که همه یادشان هست، با خطای داورِ بازی عوض نمی‌شود.",
             (S("talk", "ali_daei", "با علی دایی معامله کن.")),
             reward_xp=45, reward_currency=85),
    QuestDef("side_mrbeast_challenge", "چالش مستربیست", "mrbeast", "side",
             "مستربیست، ثروتمندترین اشراف‌زاده جهان، چالش می‌دهد: کی بیشتر در یک اتاق می‌ماند؟ جایزه‌اش یک اجرای خنده‌دار در تاریخ بازی است.",
             (S("talk", "mrbeast", "وارد چالش مستربیست شو.")),
             reward_xp=55, reward_currency=75),
    QuestDef("side_aria_meat", "مافیای گوشت", "aria_keoxer", "side",
             "آریا کئوکسر مافیای گوشت لهستان را کنترل می‌کند؛ منویش را تست کن، صورتحسابش را نه.",
             (S("talk", "aria_keoxer", "پیش آریا برو و غذای مافیا را بچش.")),
             reward_xp=50, reward_currency=45),
    QuestDef("side_spain_revolt", "تاج مسی، پرچم رونالدو", "ronaldo", "side",
             "مسی پادشاه اسپانیاست؛ رونالدو انقلاب جدایی پرتغال را رهبری می‌کند. تو تماشاچی‌ای یا طرف؟ داستان هر دو را نگه می‌دارد.",
             (S("talk", "messi", "با پادشاه مسی صحبت کن."),
              S("talk", "ronaldo", "با رونالدو، رهبر مخالفان، صحبت کن.")),
             reward_xp=80, reward_currency=60),
    QuestDef("side_machiavelli_ronaghi", "ماکیاولی و رونقی", "machiavelli", "side",
             "ماکیاولی دشمن قسم‌خورده مهرداد رونقی است؛ رونقی هم دقیقاً همین حس را به ماکیاولی دارد. میانجی‌گری کن یا تماشا؟",
             (S("talk", "machiavelli", "حرف ماکیاولی را بشنو."),
              S("talk", "mehrdad_ronaghi", "جواب رونقی را هم بشنو.")),
             reward_xp=60, reward_currency=45),
]}



def get_quest(quest_id: str) -> QuestDef:
    try:
        return QUESTS[quest_id]
    except KeyError:
        raise KeyError(f"unknown quest {quest_id!r}") from None


# Dialogue scenes keyed by (character_id, quest_id-or-None). The Sandy /
# Lincoln bakery joke from the design doc is preserved verbatim.
DIALOGUES: dict[tuple[str, str | None], list[tuple[str, str]]] = {
    ("hichkas", "main_prologue"): [
        ("هیچکس", "تو وارث وصیت‌نامه‌ای. Convergence مرز تاریخ‌ها را برداشته؛ حالا باخ و ترامپ همسایه‌اند."),
        ("هیچکس", "هدف، از همان روز اول روشن است: امید دانا. اما راه، از دلِ همه این آدم‌های عجیب می‌گذرد."),
        ("هیچکس", "من پدر معنوی‌اتم؛ هر وقت کم آوردی، برگرد پیش آتش‌بانی."),
    ],
    ("dio", "main_first_boss"): [
        ("رانی جیمز دیو", "اولین باس همیشه سخت‌ترین نیست؛ عجیب‌ترین است. من کنارت می‌مانم."),
        ("رانی جیمز دیو", "هورن را بالا نگه دار. وقتی الگویش را شناختی، بزن."),
    ],
    ("moses", "main_sea_passage"): [
        ("موسی", "دریا راه را فقط به کسی نشان می‌دهد که اول کارش را تمام کرده باشد."),
        ("موسی", "مار نیل را کنار بزن، برگرد؛ نامه عبور را می‌دهم."),
    ],
    ("nima_shirpour", "main_europe_war"): [
        ("نیما شیرپور", "چنگیز خان را برکنار کردم. از لهستان به اروپا می‌روم. نه از سرِ کینه؛ از سرِ نظم."),
        ("نیما شیرپور", "هدف نهایی‌ام قرارداد ممنوعیت سلاح هسته‌ای است. جنگ را شروع می‌کنم تا صلح را امضا کنم — عجیب است، می‌دانم."),
        ("نیما شیرپور", "تو مجبور نیستی کنارم بجنگی. انتخاب، انتخاب توست."),
    ],
    ("genghis_khan", "main_europe_war"): [
        ("چنگیز خان", "خرخر... خرخر... (چنگیز همیشه خواب است؛ بیدار کردنش در داستان یعنی پایان او.)"),
    ],
    ("armin_navabi", "main_rescue_prince"): [
        ("آرمین نوابی", "من دشمن شماره یک امید دانام. شاهزاده را او گرفته، من هم می‌خواهم نجاتش دهم."),
        ("آرمین نوابی", "رقیب توام، نه فرمانده‌ات. آخر راه، هر کس زودتر رسید، هر کس انتخاب کرد."),
    ],
    ("mohsen_namjoo", "main_rescue_prince"): [
        ("محسن نامجو", "دلقک دربار بودن یعنی همه چیز را ببینی و هیچ‌کس جدی‌ات نگیرد. دقیقاً برای همین، همه رازها پیش من است."),
        ("محسن نامجو", "امید در قلعه‌اش می‌خندد؛ شاهزاده در برجش ساکت است. همین کافی است برای شروع."),
    ],
    ("abraham_lincoln", "side_sandy"): [
        ("سندی", "آقا لینکلن، شیرینی بدون شکر دارید؟"),
        ("لینکلن", "دستمال کاغذی."),
        ("راوی", "سندی خندید؛ اما خنده‌اش چیزی را پنهان می‌کرد که بعداً فهمیدیم."),
    ],
    ("sandy", "side_sandy"): [
        ("سندی", "شوخی لینکلن را همه می‌خندند. اما من شیرینی بدون شکر می‌خواهم چون..."),
        ("سندی", "سگم دیابت دارد و شیرینی‌فروشِ پاریس فقط برای او می‌خرد. شوخی، تمامِ حقیقت نبود."),
    ],
    ("freddie_mercury", "side_freddie_concert"): [
        ("فردی مرکوری", "آیا ملکه‌ام؟ صحنه جوابش را هر شب عوض می‌کند؛ امشب تو ملکه‌ای، من فقط خواننده‌ام."),
    ],
    ("donald_trump", "side_trump_bet"): [
        ("ترامپ", "معمای من را حل کن، سکه‌ات دوبرابر می‌شود. هیچ پولی واقعی نیست؛ فقط اعتباره. اعتبار هم واقعی نیست، ولی حس خوبی دارد."),
    ],
    ("davinci", "side_davinci_potions"): [
        ("داوینچی", "هر سه معجون امتحان شده‌اند. یکی‌اش را من خورده‌ام. کدام؟ نقاشی بعدی‌ام لو می‌دهد."),
    ],
    ("muhammad", "side_reading_with_muhammad"): [
        ("محمد", "خواندن، راهی است برای شنیدن. امروز با هم حرف‌ها را کنار هم می‌گذاریم."),
        ("راوی", "صحنه نمادین است: نور در غار، کتابی بسته، و شاگردی که صبورانه یاد می‌گیرد."),
    ],
    ("imam_ali", "side_praise_contest"): [
        ("امام علی", "مسابقه مدح؟ قبول. هر کس بهتر از محمد تعریف کند، برنده است. داور، سپرِ کودکانه حسین است — نماد مراقبت، نه جنگ."),
    ],
    ("ruhollah_khomeini", "side_make_him_laugh"): [
        ("روح‌الله خمینی", "اخمویم. شوخی بگو تا ببینیم لبخند، در این جهان گمشده یا پیدا می‌شود."),
    ],
    ("mojtaba_khamenei", "side_never_found"): [
        ("یادداشت روی صندلی خالی", "«رسیدم، نبودم. دوباره تلاش کن، در کشور بعدی.» — مجتبی"),
    ],
    ("machiavelli", "side_machiavelli_ronaghi"): [
        ("ماکیاولی", "رونقی؟ او دشمن قسم‌خورده من است. در کتاب بعدی‌ام فصلِ او را می‌نویسم."),
    ],
    ("mehrdad_ronaghi", "side_machiavelli_ronaghi"): [
        ("مهرداد رونقی", "ماکیاولی؟ دقیقاً همان حسی را نسبت به او دارم. برو بهش بگو."),
    ],
    ("charlie_kirk", "side_charlie_biden"): [
        ("چارلی کرک", "در این خطِ داستانی خیالی، قرار است با بایدن درگیر شوم و بعد از داستان کنار بروم. برویم ببینیم."),
    ],
    ("joe_biden", "side_charlie_biden"): [
        ("جو بایدن", "راهزن خواب‌آلودم... وسط سرقت خوابم برد... چی می‌گفتی؟"),
    ],
    ("zuckerberg", "side_zuckerberg_trust"): [
        ("مارک زاکربرگ", "می‌دانم امید دانا کجاست. اعتماد می‌کنی؟ من هم نمی‌دانم باید بکنی یا نه؛ همین جالبش می‌کند."),
    ],
    ("genghis_khan", None): [
        ("چنگیز خان", "خرخر... (همیشه خواب است.)"),
    ],
}



def dialogue_for(character_id: str, quest_id: str | None = None) -> list[tuple[str, str]]:
    if quest_id and (character_id, quest_id) in DIALOGUES:
        return list(DIALOGUES[(character_id, quest_id)])
    if (character_id, None) in DIALOGUES:
        return list(DIALOGUES[(character_id, None)])
    return []
