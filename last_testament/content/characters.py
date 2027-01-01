"""Character registry — pure data for every person in the design doc.

IMPORTANT (in-world framing): all roles below are for the *fictional,
alternate* version of the world after «The Convergence». They are story
roles inside the game, not claims about the real lives of real people.
Adding a character = adding one row here (+ optionally a quest/boss row).
Religious figures are referenced through symbolic scenes; portraits are
never generated for them (see assets/pixel_art.py).
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CharacterDef:
    id: str
    name_fa: str
    name_en: str
    role: str          # role inside the fictional world
    kind: str          # main | political | boss | music | scientist | religious | internet | merchant | trainer | npc
    country_id: str
    description: str = ""
    quest_hooks: tuple[str, ...] = ()
    boss_id: str | None = None


def _c(id, fa, en, role, kind, country, desc="", quests=(), boss=None):
    return CharacterDef(id, fa, en, role, kind, country, desc, tuple(quests), boss)


CHARACTERS: dict[str, CharacterDef] = {c.id: c for c in [
    # ---- main / political ----
    _c("reza_pahlavi", "شاهزاده رضا پهلوی", "Prince Reza Pahlavi", "پادشاه ایران در جهان بازی؛ توسط امید دانا گروگان گرفته شده و بازیکن باید نجاتش دهد", "main", "persia", "امید آخرین نامه پادشاه است؛ نجات او سرنوشت ایرانِ بازی را عوض می‌کند.", ("main_rescue_prince",)),
    _c("mohsen_namjoo", "محسن نامجو", "Mohsen Namjoo", "دلقک دربار امید دانا", "npc", "japan", "با گیتار و طنزش رازهای دربار را لو می‌دهد؛ اگر کسی بتواند از خنده‌اش رد شود.", ("main_rescue_prince",)),
    _c("armin_navabi", "آرمین نوابی", "Armin Navabi", "دشمن شماره یک امید دانا؛ خودش هم قصد نجات شاهزاده را دارد", "main", "persia", "رقیب بازیکن، نه دوست اجباری‌اش. انتخاب آخر با بازیکن است.", ("main_rescue_prince",)),
    _c("omid_dana", "امید دانا", "Omid Dana", "دشمن اصلی بازی و هدف نهایی بازیکن", "boss", "persia", "نامش «امید» است اما وصیت‌نامه علیه اوست.", ("main_rescue_prince",), boss="omid_dana"),
    _c("nima_shirpour", "نیما شیرپور", "Nima Shirpour", "امپراطور ژاپن؛ چنگیز خان را برکنار می‌کند و از مسیر لهستان به اروپا حمله می‌کند", "main", "japan", "سیاست‌مدار، جنگ‌طلب نیست؛ دنبال صلحی است که با قرارداد مهر شود.", ("main_europe_war",)),
    _c("donald_trump", "دونالد ترامپ", "Donald Trump", "صاحب مرحله معمایی بر اساس جملات عجیبش و رقیب شرط‌بندی خیالی (بدون پول واقعی)", "npc", "usa", "معماهایش را ببرید تا سکه خاطره بگیرید؛ هیچ پولی در کار نیست.", ("side_trump_bet",)),
    _c("mossadegh_dracula", "محمد مصدق", "Mohammad Mossadegh", "در نقش دراکولا؛ حاکم شب‌زنده‌دار قلعه‌ای که قانون اساسی را با دندان امضا می‌کند", "boss", "austria", "در نسخه تخیلی بازی، دراکولای وطن‌پرستِ قانون اساسی است.", (), boss="mossadegh_dracula"),
    _c("ali_khamenei", "علی خامنه‌ای", "Ali Khamenei", "پیرمردی دوست‌داشتنی در طنز جهان بازی با موضعی ضد اسلام افراطی در داستان خیالی", "npc", "persia", "در این روایت تخیلی بیشتر با شوخی و نصیحت پیرمردانه حضور دارد.", ("side_praise_contest",)),
    _c("ruhollah_khomeini", "روح‌الله خمینی", "Ruhollah Khomeini", "همیشه اخمو؛ بازیکن باید تلاش کند او را بخنداند", "npc", "persia", "سه شوخی، سه شکست، یک لبخند احتمالی.", ("side_make_him_laugh",)),
    _c("mojtaba_khamenei", "مجتبی خامنه‌ای", "Mojtaba Khamenei", "شخصیتی که همیشه غایب است؛ بازیکن بارها فکر می‌کند پیدایش می‌کند اما هیچ‌وقت نه", "npc", "persia", "نشانه‌اش: صندلی خالی و یک یادداشت «رسیدم، نبودم».", ("side_never_found",)),
    _c("reza_shah", "رضا شاه", "Reza Shah", "بازیکن به او کمک می‌کند شهری را از دست استیون هاوکینگ نجات دهد", "npc", "persia", "کلاه پهلوی، اراده پهلوی؛ دشمنش یک ماشین زمان است.", ("side_reza_shah_city",), boss="hawking"),
    _c("barack_obama", "باراک اوباما", "Barack Obama", "باس چندمرحله‌ای؛ در فاز دومِ جهان فانتزی چهره واقعی‌اش در داستان آشکار می‌شود", "boss", "usa", "فاز دوم فقط یک افشای داستانی درون بازی است، نه ادعای تاریخی.", (), boss="obama"),
    _c("abraham_lincoln", "آبراهام لینکلن", "Abraham Lincoln", "صاحب شیرینی‌فروشی در پاریس", "merchant", "france", "«شیرینی بدون شکر دارید؟» — «دستمال کاغذی.»", ("side_sandy",)),
    _c("george_bush", "جورج بوش", "George Bush", "امپراطور خطرناک و عصبانی اسکاندیناوی", "boss", "scandinavia", "زمستان برایش بهانه‌ای برای عصبانی شدن است.", (), boss="george_bush"),
    _c("joe_biden", "جو بایدن", "Joe Biden", "راهزن خواب‌آلود و کلاهبردار", "npc", "usa", "وسط سرقت خوابش می‌برد؛ این بهترین فرصت بازیکن است.", ("side_charlie_biden",)),
    _c("messi", "لیونل مسی", "Lionel Messi", "پادشاه اسپانیا", "political", "spain", "با توپ می‌برد، با سکوت حکمرانی می‌کند.", ("side_spain_revolt",)),
    _c("ronaldo", "کریستیانو رونالدو", "Cristiano Ronaldo", "رهبر مخالفان اسپانیا؛ قصد انقلاب جدایی‌طلبانه در پرتغال را دارد", "political", "portugal", "«سیو» را هم در سیاست امتحان می‌کند.", ("side_spain_revolt",)),
    _c("ali_daei", "علی دایی", "Ali Daei", "تاجر ایرانی", "merchant", "persia", "بهترین معامله‌اش همان گل افسانه‌ای است که همه یادشان هست.", ("side_ali_daei_trade",)),
    _c("khayyam", "خیام", "Khayyam", "پادشاه آتئیست اتریش", "political", "austria", "رباعی حکمرانی می‌کند و ظرف شرابش را با منطق پر می‌کند.", ("side_sandy",)),
    _c("zuckerberg", "مارک زاکربرگ", "Mark Zuckerberg", "شخصیتی مرموز؛ بازیکن نمی‌داند به او اعتماد کند یا نه", "npc", "usa", "همه چیز را می‌داند، هیچ چیز را کامل نمی‌گوید.", ("side_zuckerberg_trust",)),
    _c("fidel_castro", "فیدل کاسترو", "Fidel Castro", "نیمی از باس دونفره با چه گوارا با رابطه‌ای عاطفی در نسخه تخیلی بازی", "boss", "cuba", "بحثشان عاشقانه است و حمله‌شان هماهنگ.", (), boss="fidel_che"),
    _c("che_guevara", "چه گوارا", "Che Guevara", "نیمی از باس دونفره با فیدل کاسترو", "boss", "cuba", "هر فاز، نوبت یکی‌شان برای حمله است.", (), boss="fidel_che"),
    _c("machiavelli", "ماکیاولی", "Machiavelli", "دشمن قسم‌خورده مهرداد رونقی", "npc", "italy", "درباره قدرت کتاب نوشته؛ درباره مهرداد رونقی فصل جداگانه.", ("side_machiavelli_ronaghi",)),
    _c("mehrdad_ronaghi", "مهرداد رونقی", "Mehrdad Ronaghi", "دشمن قسم‌خورده ماکیاولی", "npc", "italy", "خوش‌نام، خوش‌صحبت، و مطلقاً بی‌میل به ماکیاولی.", ("side_machiavelli_ronaghi",)),
    _c("cyrus", "کوروش کبیر", "Cyrus the Great", "وقتی بازیکن تصمیمات بد زیادی می‌گیرد ظاهر می‌شود و ابراز تأسف و ناامیدی می‌کند", "npc", "persia", "ظاهر شدنش یعنی کارنامه تصمیم‌هایت به خط قرمز رسیده.", (), ),
    _c("alexander", "الکساندر کبیر", "Alexander the Great", "باس", "boss", "greece", "هنوز هم دنبال افق بعدی است.", (), boss="alexander"),
    _c("caesar", "ژولیوس سزار", "Julius Caesar", "باس", "boss", "rome", "حتی در بازی هم به سنا اعتماد ندارد.", (), boss="caesar"),
    _c("genghis_khan", "چنگیز خان", "Genghis Khan", "همیشه خواب است؛ اگر بازیکن بیدارش کند شکست می‌خورد و می‌میرد (در داستان)", "npc", "japan", "نیما شیرپور او را برکنار کرده؛ خواب عمیقش تاریخ را نگه داشته.", ("main_europe_war",)),
    # ---- music & entertainment ----
    _c("kanye_west", "کانیه وست", "Kanye West", "برده قرارداد کهنه موسیقی در جهان بازی؛ بازیکن می‌تواند بند رهایی‌اش را پیدا کند", "npc", "usa", "بردگی‌اش قراردادی و خیالی است؛ آزادش کن، برده‌دار نیستی.", ("side_kanye_contract",)),
    _c("dio", "رانی جیمز دیو", "Ronnie James Dio", "هنگام مبارزه با باس اول به بازیکن کمک می‌کند", "music", "persia", "وقتی باس اول ظاهر می‌شود، هورن‌های دیو از آسمان می‌آیند.", ("main_first_boss",)),
    _c("beethoven", "بتهوون", "Beethoven", "با سینتی‌سایزر موسیقی مدرن اجرا می‌کند", "music", "austria", "نه قلم‌مو، نه سمفونی؛ سینتی‌سایزر و باس سنگین.", ("side_beethoven_synth",)),
    _c("bach", "باخ", "J.S. Bach", "باس", "boss", "austria", "فوگی به پیچیدگی هزارتو؛ ریتمش را یاد بگیر.", (), boss="bach"),
    _c("kourosh_yaghmaei", "کوروش یغمایی", "Kourosh Yaghmaei", "مأموریت فرعی", "music", "persia", "گیتارش را گم کرده؛ پیدا کنی، یک اجرای کوچک هدیه می‌دهد.", ("side_yaghmaei_guitar",)),
    _c("ebi", "ابی", "Ebi", "باس مأموریت فرعی", "boss", "persia", "صدایش آن‌قدر بلند است که فقط با ریتم می‌شود شکستش داد.", (), boss="ebi"),
    _c("freddie_mercury", "فردی مرکوری", "Freddie Mercury", "بازیکن وارد کنسرتش می‌شود و با شوخی عجیب درباره شخصیت صحنه‌ای او مواجه می‌شود", "music", "italy", "«آیا ملکه‌ام؟» — صحنه، جواب‌های خودش را دارد.", ("side_freddie_concert",)),
    _c("hichkas", "هیچکس", "Hichkas", "پدر معنوی بازیکن", "main", "persia", "اولین کسی که وصیت‌نامه را به دستت می‌رساند.", ("main_prologue",)),
    _c("sandy", "سندی", "Sandy", "شخصیت طنزآمیزی که مأموریتش به داستانی عمیق و غم‌انگیز تبدیل می‌شود", "npc", "france", "شیرینی بدون شکر می‌خواهد؛ دلیلی دارد که هیچ شوخی‌ای بی‌دلیل نیست.", ("side_sandy",)),
    # ---- scientists ----
    _c("davinci", "لئوناردو داوینچی", "Leonardo da Vinci", "هنرمندی بسیار پیشرو و عجیب؛ معجون‌ها و اکسیرهای خیالی می‌دهد و بازیکن میانشان انتخاب می‌کند", "merchant", "italy", "هر معجون یک نقاشی است؛ بعضی‌ها منفجر می‌شوند.", ("side_davinci_potions",)),
    _c("hawking", "استیون هاوکینگ", "Stephen Hawking", "دوست دوران کودکی امید دانا؛ در نسخه تخیلی بازی شهری را با ماشین زمان گرفته و حاکم مستبد آن شده. باس است", "boss", "persia", "بدیِ شخصیت کاملاً از ماشین زمان و مستبد بودن می‌آید، نه از هیچ ویژگی واقعی آدم‌ها.", ("side_reza_shah_city",), boss="hawking"),
    _c("newton", "نیوتن", "Isaac Newton", "آموزش و ارتقای مهارت‌های دفاعی", "trainer", "persia", "سیب هنوز می‌افتد؛ تو یاد می‌گیری چطور نیفتی.", ("side_trainers",)),
    _c("tesla", "نیکولا تسلا", "Nikola Tesla", "آموزش و ارتقای مهارت‌های تهاجمی", "trainer", "persia", "برق، بهترین معلم حمله است.", ("side_trainers",)),
    _c("einstein", "آلبرت انیشتین", "Albert Einstein", "آموزش و ارتقای مهارت‌های هوش", "trainer", "austria", "نسبیت: زمانِ نوبت دشمن را کند کن.", ("side_trainers",)),
    _c("freud", "فروید", "Sigmund Freud", "ارائه‌دهنده آیتم‌های جادویی ارزشمند", "merchant", "austria", "خواب‌هایت را می‌خواند و آیتم می‌دهد؛ گاهی هر دو.", ("side_freud_items",)),
    _c("farshid", "فرشید مشعرپور", "Farshid Masharpour", "مرتاض هندی با توانایی ایجاد زلزله و حوادث طبیعی", "npc", "india", "زلزله‌اش در بازی فقط یک لرزش نمایشی امن است.", ("side_farshid_quake",)),
    _c("hossein_shahidi", "حسین شهیدی", "Hossein Shahidi", "دانشمند فیزیک، تازه پروفسور شده و مشغول کشف پدیده‌های مختلف", "scientist", "india", "هر پدیده یک یادداشت آزمایشگاهی و یک انفجار کوچک.", ("side_farshid_quake",)),
    _c("damon_barzo", "دامون برزو", "Damon Barzo", "دانشمند هندسه فرانسوی که ارتباط بین بازیکنان را برقرار می‌کند", "scientist", "france", "هندسه‌اش گروه‌ها را به هم وصل می‌کند؛ قلب شبکه بازی.", ("side_geometry_link",)),
    # ---- religious / historical ----
    _c("jesus", "عیسی مسیح", "Jesus", "اولین باس بازی؛ با توانایی‌های فانتزی و طنزآمیز مبارزه می‌کند و دیو کمک می‌کند", "boss", "persia", "روی آب راه می‌رود، نان زیاد می‌کند و با دیو هم‌صحنه می‌شود؛ لحن بازی طنزِ محترمانه است، نه تمسخر اعتقاد.", ("main_first_boss",), boss="jesus_first"),
    _c("muhammad", "محمد", "Muhammad", "مأموریتی که بازیکن کمک می‌کند خواندن و نوشتن بیاموزد تا جبرئیل قرآن را نازل کند", "religious", "arabia", "در این روایت تلاشی محترمانه و آموزشی است؛ صحنه‌ها نمادین‌اند و تصویری از ایشان کشیده نمی‌شود.", ("side_reading_with_muhammad",)),
    _c("moses", "موسی", "Moses", "بازیکن باید مأموریت او را انجام دهد تا اجازه عبور از دریای مهم را بگیرد", "religious", "egypt", "عصا، دریا، و یک نامه عبور.", ("main_sea_passage",)),
    _c("buddha", "بودا", "Buddha", "مینی‌باس", "boss", "india", "آرام است؛ مبارزه‌اش یعنی باید آرام‌تر از او باشی.", (), boss="buddha"),
    _c("zoroaster", "زرتشت", "Zoroaster", "آموزش و ارتقای مهارت‌های ایمان (Faith)", "trainer", "persia", "روشنی، سپرِ دوم توست.", ("side_trainers",)),
    _c("imam_ali", "امام علی", "Imam Ali", "بازیکن با او رقابت می‌کند تا معلوم شود چه کسی بهتر می‌تواند از محمد تعریف و تمجید کند", "religious", "arabia", "مسابقه مدح؛ برنده‌اش ادب است.", ("side_praise_contest",)),
    _c("imam_hussain", "امام حسین", "Imam Hussain", "سربازی با سپری با نماد کودکانه؛ در بازی هیچ آسیبی به کودک نشان داده نمی‌شود", "religious", "arabia", "سپرش نماد مراقبت است، نه ابزار جنگ؛ بازی آن را همین‌طور نگه می‌دارد.", ("side_praise_contest",)),
    # ---- internet / satire ----
    _c("mrbeast", "مستربیست", "MrBeast", "ثروتمندترین اشراف‌زاده جهان", "merchant", "usa", "چالش‌هایش پولدارترین جایزه‌های قاره را دارند.", ("side_mrbeast_challenge",)),
    _c("andrew_tate", "اندرو تیت", "Andrew Tate", "مینی‌باس زن‌ستیز؛ بازیکن با همکاری زنان او را شکست می‌دهد و در پایان با پیامدهای رفتارش روبه‌رو می‌شود", "boss", "usa", "پیروزی با کار گروهی و عقل جمعی به دست می‌آید، نه خشونت.", ("side_andrew_tate",), boss="andrew_tate"),
    _c("aria_keoxer", "آریا کئوکسر", "Aria Keoxer", "رستوران‌دار مجارستانی که مافیای گوشت را کنترل می‌کند", "merchant", "poland", "منویش خطرناک است؛ صورتحسابش نه.", ("side_aria_meat",)),
    _c("charlie_kirk", "چارلی کرک", "Charlie Kirk", "در خط داستانی خیالی بازی با جو بایدن درگیر می‌شود و از داستان کنار می‌رود", "npc", "usa", "این یک خروج داستانی در جهان تخیلی است، نه ادعایی درباره سرنوشت واقعی او.", ("side_charlie_biden",)),
    _c("ostad_shojaei", "استاد شجاعی فیزیک", "Ostad Shojaei", "شخصیت اختصاصی بازی؛ جزئیات نقش او در آینده مشخص خواهد شد", "npc", "persia", "منتظر فصل‌های بعد؛ فعلاً فقط یک تخته سیاه و معادله دارد."),
]}


def get_character(character_id: str) -> CharacterDef:
    try:
        return CHARACTERS[character_id]
    except KeyError:
        raise KeyError(f"unknown character {character_id!r}") from None


def characters_in(country_id: str) -> list[CharacterDef]:
    return [c for c in CHARACTERS.values() if c.country_id == country_id]
