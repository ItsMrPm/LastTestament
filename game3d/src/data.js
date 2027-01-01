// The Last Testament 3D — game data distilled from the master design doc.
// Zones, characters, enemies/bosses, items and quests are all data here;
// adding content = adding rows, the engine stays untouched.

export const ZONES = {
  persia:    { name: "ایران", en: "Persia", x: 0, z: 85, r: 42, style: "castle", sky: 0x2a1545, ground: 0x6b4a2f, accent: 0xe0a83c, music: "دف و نی دور آتش", desc: "آغاز وصیت‌نامه؛ روستای هیچکس، مربیان و آتش‌بانی اصلی.", bossGate: "omid_castle" },
  india:     { name: "هند", en: "India", x: -85, z: 35, r: 34, style: "dome", sky: 0x0d2b3e, ground: 0x3f7a4a, accent: 0xe8b64c, music: "تنبور سحرگاهی", desc: "فرشید مرتاض، حسین شهیدی تازه‌پروفسور و بودای ساکت." },
  arabia:    { name: "عربستان", en: "Arabia", x: -55, z: -15, r: 32, style: "dome", sky: 0x2b1a4d, ground: 0xc2a15c, accent: 0xf2c14e, music: "عود شبانه", desc: "سرزمین نمادها؛ صحنه‌ها نمادین و محترمانه‌اند.", lockedBy: "level:2" },
  egypt:     { name: "مصر", en: "Egypt", x: -110, z: -50, r: 34, style: "pyramid", sky: 0x33143a, ground: 0xd9b26a, accent: 0xffd166, music: "نی و دایره‌زنگی", desc: "موسی، نیل و مار نیل؛ نامهٔ عبور از این‌جا به اروپا راه می‌دهد." },
  japan:     { name: "ژاپن", en: "Japan", x: 125, z: 55, r: 34, style: "torii", sky: 0x101d42, ground: 0x5d7a52, accent: 0xe05a7a, music: "شامیسن بارانی", desc: "نیما شیرپور امپراطور است؛ چنگیز روی تخت خوابش برکنار مانده.", lockedBy: "level:3" },
  poland:    { name: "لهستان", en: "Poland", x: 55, z: -15, r: 32, style: "castle", sky: 0x16233f, ground: 0x71835c, accent: 0xc9d6df, music: "ویولن سرد شمالی", desc: "دروازهٔ حملهٔ نیما به اروپا و مافیای گوشت آریا.", lockedBy: "quest:main_sea_passage" },
  austria:   { name: "اتریش", en: "Austria", x: 25, z: -78, r: 34, style: "church", sky: 0x1d1430, ground: 0x60785a, accent: 0xd4af37, music: "والس شکسته", desc: "خیام پادشاه، بتهوون با سینتی‌سایزر، باخِ فوگ‌نویس و فروید.", lockedBy: "quest:main_sea_passage" },
  france:    { name: "فرانسه", en: "France", x: -32, z: -88, r: 34, style: "church", sky: 0x14213d, ground: 0x6b7f5e, accent: 0xfca311, music: "آکاردئون نیمه‌شب", desc: "پاریس: شیرینی‌فروشی لینکلن، سندی و دامون برزو.", lockedBy: "quest:main_sea_passage" },
  italy:     { name: "ایتالیا", en: "Italy", x: 78, z: -98, r: 32, style: "columns", sky: 0x0f2e2e, ground: 0x7a9a5e, accent: 0xe9c46a, music: "ماندولین غروب", desc: "داوینچی و معجون‌ها، ماکیاولی و رونقی، کنسرت فردی.", lockedBy: "quest:main_sea_passage" },
  spain:     { name: "اسپانیا", en: "Spain", x: -88, z: -98, r: 32, style: "castle", sky: 0x2b1030, ground: 0xa8874f, accent: 0xf2a03d, music: "گیتار فلامنکو", desc: "مسی پادشاه است؛ سایهٔ جدایی پرتغال روی تاجش سنگین است.", lockedBy: "quest:main_sea_passage" },
  portugal:  { name: "پرتغال", en: "Portugal", x: -128, z: -72, r: 30, style: "ship", sky: 0x0e2a47, ground: 0x7a8a5a, accent: 0xffd166, music: "فادوی دریایی", desc: "رونالدو و یاران شورشی‌اش در بندر لیسبون.", lockedBy: "quest:main_sea_passage" },
  scandinavia:{ name: "اسکاندیناوی", en: "Scandinavia", x: 95, z: -152, r: 36, style: "castle", sky: 0x0b1e3a, ground: 0xdfe9f2, accent: 0xbfe3ff, music: "طبل جنگ وایکینگی", desc: "جورج بوش، امپراطور عصبانی سرما.", lockedBy: "boss:bach" },
  greece:    { name: "یونان", en: "Greece", x: 148, z: -78, r: 32, style: "columns", sky: 0x12294d, ground: 0xbfae7a, accent: 0xf4d35e, music: "لیر باستانی", desc: "الکساندر هنوز افق بعدی را می‌خواهد.", lockedBy: "level:6" },
  rome:      { name: "روم", en: "Rome", x: 122, z: -118, r: 32, style: "columns", sky: 0x2d0a1e, ground: 0x9a8a68, accent: 0xe0aa3e, music: "بوق برنجی لژیون", desc: "سزار در تالار سنای خیالی‌اش منتظرت است.", lockedBy: "level:7" },
  cuba:      { name: "کوبا", en: "Cuba", x: -152, z: -18, r: 32, style: "ship", sky: 0x10243e, ground: 0x86a860, accent: 0xffcc5c, music: "رومبا و ترومپت", desc: "فیدل و چه؛ باس دونفره‌ای که فازها دست‌به‌دست می‌شوند.", lockedBy: "level:5" },
  usa:       { name: "آمریکای Convergence", en: "Convergence America", x: -162, z: 72, r: 38, style: "city", sky: 0x0d0d26, ground: 0x555a66, accent: 0x4cc9f0, music: "جاز نیمه‌شب نئونی", desc: "اوباما باسِ چندمرحله‌ای، ترامپ و معماهایش، زاکربرگ مرموز.", lockedBy: "level:8" },
};

export const OMID_CASTLE = { x: -38, z: 118, name: "قلعهٔ امید دانا" };

// id, name, role, zone, dx, dz, color, dialogue lines, quest hooks / bossId
const C = (id, name, role, zone, dx, dz, color, dialogue, extra = {}) =>
  ({ id, name, role, zone, dx, dz, color, dialogue, ...extra });

export const CHARACTERS = [
  C("hichkas", "هیچکس", "پدر معنوی بازیکن", "persia", -6, -4, 0x3a5a8c, ["تو وارث وصیت‌نامه‌ای. Convergence مرز تاریخ‌ها را برداشته؛ حالا باخ و ترامپ همسایه‌اند.", "هدف از روز اول روشن است: امید دانا. اما راه از دل همهٔ این آدم‌های عجیب می‌گذرد."], { quest: "main_prologue" }),
  C("dio", "رانی جیمز دیو", "همراه باس اول", "persia", 5, -2, 0x8c2f39, ["اولین باس همیشه سخت‌ترین نیست؛ عجیب‌ترین است. من کنارت می‌مانم.", "هورن را بالا نگه دار. وقتی الگویش را شناختی، بزن. 🎸"], { quest: "main_first_boss" }),
  C("jesus", "عیسی مسیح", "اولین باس (نمای نمادین نور و آب)", "persia", 10, -16, 0xf2e6c8, ["«صلح بر این خانه.» — صحنه نمادین است: نور، آب و نانی که زیاد می‌شود. دیو کنارت می‌جنگد."], { bossId: "jesus_first", symbolic: true }),
  C("reza_pahlavi", "شاهزاده رضا پهلوی", "گروگان امید دانا", "persia", -13, 30, 0xd4af37, ["«وصیت‌نامه را پس بگیر... من این‌جا می‌مانم تا نجاتم بدهی. مراقب آرمین باش؛ او هم می‌خواهد مرا نجات دهد — برای خودش.»"], { caged: true }),
  C("armin_navabi", "آرمین نوابی", "دشمن شماره یک امید دانا، رقیب تو", "persia", -10, 8, 0x5e4a8c, ["من دشمن شماره یک امید دانام و شاهزاده را او گرفته. رقیب توام، نه فرمانده‌ات؛ آخر راه هرکس انتخاب کرد."], { quest: "main_rescue_prince" }),
  C("omid_dana", "امید دانا", "دشمن نهایی بازی", "persia", -38, 28, 0x1a1a2e, ["«وصیت‌نامه؟ من هرگز آن را دزدیدم...» — دروازهٔ قلعه فقط وقتی باز می‌شود که آرمین و نامجو را دیده باشی."], { bossId: "omid_dana", castle: true }),
  C("mohsen_namjoo", "محسن نامجو", "دلقک دربار امید دانا", "japan", 8, 6, 0xc94f7c, ["دلقک دربار بودن یعنی همه چیز را ببینی و هیچ‌کس جدی‌ات نگیرد. دقیقاً برای همین همهٔ رازها پیش من است."], { quest: "main_rescue_prince" }),
  C("ali_daei", "علی دایی", "تاجر ایرانی", "persia", 12, 4, 0x7a5a2e, ["بهترین معامله‌ام همان گلی است که همه یادشان هست؛ با خطای داور بازی عوض نمی‌شود. نان گرم داری؟"], { quest: "side_ali_daei_trade" }),
  C("tesla", "نیکولا تسلا", "مربی قدرت تهاجمی", "persia", -12, -8, 0x4cc9f0, ["برق بهترین معلم حمله است. بیا قدرتت را شارژ کنی."], { trainer: "strength", quest: "side_trainers" }),
  C("newton", "نیوتن", "مربی دفاع", "persia", -14, 2, 0x86a860, ["سیب هنوز می‌افتد؛ تو یاد می‌گیری چطور نیفتی. دفاع یعنی دانستنِ عکس‌العمل."], { trainer: "defense", quest: "side_trainers" }),
  C("zoroaster", "زرتشت", "مربی ایمان", "persia", 0, -14, 0xf2c14e, ["روشنی سپر دوم توست. ایمانت را تمرین بده."], { trainer: "faith", quest: "side_trainers" }),
  C("kourosh_yaghmaei", "کوروش یغمایی", "گیتارش را گم کرده", "persia", 16, 10, 0x9c6b3c, ["ابی راه را با صدای بلندش بسته... اول او را ساکت کن، بعد گیتارم را پس بده."] , { quest: "side_yaghmaei_guitar" }),
  C("ebi", "ابی", "باس فرعی موسیقی", "persia", 22, 16, 0x6b2d5c, ["صدای من دیوارها را می‌لرزاند!"], { bossId: "ebi" }),
  C("ruhollah_khomeini", "روح‌الله خمینی", "همیشه اخمو؛ بخندانش", "persia", -4, 12, 0x4a4a55, ["اخمویم. شوخی بگو تا ببینیم لبخند در این جهان گمشده یا پیدا می‌شود."], { quest: "side_make_him_laugh" }),
  C("ali_khamenei", "علی خامنه‌ای", "پیرمرد دوست‌داشتنی طنز بازی", "persia", -8, 14, 0x7a6a4a, ["پسرم، اول صبر؛ بعد شمشیر. در این روایتِ خیالی، نصیحت پیرمردانه گاه از هر ضربه‌ای قوی‌تر است."]),
  C("mojtaba_khamenei", "مجتبی خامنه‌ای", "همیشه غایب", "persia", 8, 12, 0x999999, ["«رسیدم، نبودم. دوباره تلاش کن؛ در کشور بعدی.» — صندلی خالیِ مجتبی"], { emptyChair: true, quest: "side_never_found" }),
  C("cyrus", "کوروش کبیر", "وقتی تصمیم‌های بد می‌گیری ظاهر می‌شود", "persia", 3, 18, 0xc9a227, ["تاریخ را با تصمیم‌های بهتر می‌سازند... امیدوارم این بار راهت را عوض کنی."], { statue: true }),
  C("reza_shah", "رضا شاه", "می‌خواهد شهر را از هاوکینگ پس بگیرد", "persia", -20, 20, 0x5c6e46, ["شهر را ماشینِ زمانِ هاوکینگ گرفته. کمکم کن پسش بگیریم."] , { quest: "side_reza_shah_city" }),
  C("hawking", "استیون هاوکینگ", "حاکم مستبد شهر زمان (باس تخیلی)", "persia", -24, 26, 0x33526b, ["«این خط زمانی را من ساختم.» — بدیِ او فقط از ماشین زمان و استبدادش است."], { bossId: "hawking" }),
  C("ostad_shojaei", "استاد شجاعی فیزیک", "شخصیت اختصاصی بازی", "persia", 14, -10, 0x707a8c, ["تخته‌سیاه، معادله، و فصل‌های بعدی... فعلاً همین‌جا منتظرم."]),
  // India
  C("farshid", "فرشید مشعرپور", "مرتاض هندیِ زلزله‌ساز نمایشی", "india", 4, -3, 0xd97b29, ["زلزله‌ام فقط یک لرزش نمایشیِ امن است؛ برای اندازه‌گیری‌اش حسین این‌جاست."], { quest: "side_farshid_quake" }),
  C("hossein_shahidi", "حسین شهیدی", "فیزیک‌دان تازه‌پروفسور", "india", 8, 2, 0x4a7a8c, ["تازه پروفسور شدم! هر پدیده یک یادداشت آزمایشگاهی می‌خواهد... و گاهی یک انفجار کوچک."], { quest: "side_farshid_quake" }),
  C("buddha", "بودا", "مینی‌باس سکوت (نمای نمادین)", "india", -6, -8, 0xe8b64c, ["آرام است. آرام‌تر از او بزن تا نرمی‌اش خسته شود (صحنه نمادین)."], { bossId: "buddha", symbolic: true }),
  // Arabia (symbolic, respectful)
  C("muhammad", "محمد", "آموزش خواندن و نوشتن (صحنه نمادین: نور و کتاب)", "arabia", 0, -6, 0xf5efdd, ["خواندن راهی است برای شنیدن. امروز با هم حرف‌ها را کنار هم می‌گذاریم؛ جبرئیل با نور می‌آید، نه با تصویر. (صحنه نمادین)"], { quest: "side_reading_with_muhammad", symbolic: true }),
  C("imam_ali", "امام علی", "مسابقهٔ مدح", "arabia", 7, -2, 0x5e7a4a, ["مسابقهٔ مدح؟ قبول. هرکس بهتر از محمد تعریف کند برنده است؛ داور سپر کودکانهٔ حسین است — نماد مراقبت، نه جنگ."], { quest: "side_praise_contest", trainer: "charisma", symbolic: true }),
  C("imam_hussain", "امام حسین", "سرباز، سپر با نماد کودکانه (داور نمادین)", "arabia", 10, 2, 0x8c5a2e, ["سپرم نماد مراقبت است، نه جنگ؛ در بازی هیچ آسیبی به کودکی نشان داده نمی‌شود."], { symbolic: true }),
  // Egypt
  C("moses", "موسی", "کلید عبور از دریا", "egypt", 0, -4, 0x8c6a3c, ["دریا راه را فقط به کسی نشان می‌دهد که اول کارش را تمام کرده باشد. مار نیل را کنار بزن، نامهٔ عبورت را می‌گیری."], { quest: "main_sea_passage", symbolic: true }),
  // Japan
  C("nima_shirpour", "نیما شیرپور", "امپراطور ژاپن", "japan", 0, -8, 0xb03a4a, ["چنگیز خان را برکنار کردم و از لهستان به اروپا می‌روم. نه از سر کینه؛ از سر نظم.", "هدف نهایی‌ام قرارداد ممنوعیت سلاح هسته‌ای است؛ جنگ را شروع می‌کنم تا صلح را امضا کنم. تو مجبور نیستی کنارم بجنگی."], { quest: "main_europe_war" }),
  C("genghis_khan", "چنگیز خان", "همیشه خواب است", "japan", 5, -5, 0x6b5a4a, ["خرخر... خرخر... (چنگیز همیشه خواب است؛ بیدارش کنی یا نه، انتخاب با توست — در داستان بیداری‌اش پایان اوست.)"], { sleeping: true, quest: "main_europe_war" }),
  // Europe
  C("aria_keoxer", "آریا کئوکسر", "رستوران‌دار مافیای گوشت", "poland", 3, 3, 0xa03a2e, ["منوی مافیای گوشت را تست کن؛ صورتحسابش را نه."] , { quest: "side_aria_meat" }),
  C("khayyam", "خیام", "پادشاه آتئیست اتریش", "austria", -4, -6, 0x7a6a9c, ["رباعی حکمرانی می‌کند و جامش را با منطق پر می‌کند."] , { quest: "side_sandy" }),
  C("beethoven", "بتهوون", "سینتی‌سایزرزن مدرن", "austria", 6, -4, 0x4a4a6e, ["دیگر سمفونی نه؛ سینتی‌سایزر و باس سنگین! کیبوردم دست باخ است..."], { quest: "side_beethoven_synth" }),
  C("bach", "باخ", "باس فوگ‌ها", "austria", 10, -10, 0x2e2e4a, ["فوگ من هزارتو است؛ تم، پاسخ، تمِ وارونه. ریتمش را یاد بگیر... یا گم شو."], { bossId: "bach" }),
  C("einstein", "آلبرت انیشتین", "مربی هوش", "austria", -8, 4, 0xd9d9d9, ["نسبیت: زمانِ نوبت دشمن را کند کن. هوشت را تمرین بده."], { trainer: "intellect", quest: "side_trainers" }),
  C("freud", "فروید", "آیتم‌های جادویی", "austria", 12, 6, 0x8c7a5e, ["خواب‌هایت را برایم تعریف کن؛ آیتم جادویی‌ام را می‌گیری."], { quest: "side_freud_items" }),
  C("mossadegh_dracula", "محمد مصدق (دراکولا)", "دراکولای قانون اساسی", "austria", -12, -12, 0x3a1a2e, ["حتی دراکولا هم باید قانون اساسی را با دندان امضا کند."], { bossId: "mossadegh_dracula" }),
  C("abraham_lincoln", "آبراهام لینکلن", "شیرینی‌فروش پاریس", "france", 0, -3, 0x5a4a3a, ["«شیرینی بدون شکر دارید؟» — «دستمال کاغذی.»"], { quest: "side_sandy" }),
  C("sandy", "سندی", "داستانش از شوخی به عمق می‌رسد", "france", 4, -1, 0xe0a3b8, ["شوخی لینکلن را همه می‌خندند. اما من شیرینی بدون شکر می‌خواهم چون سگم دیابت دارد... و شیرینی‌فروش فقط برای او می‌خرد."], { quest: "side_sandy", dog: true }),
  C("damon_barzo", "دامون برزو", "هندسه‌دان اتصال بازیکنان", "france", -7, 5, 0x4a8c7a, ["هندسه‌ام گروه‌ها را به هم وصل می‌کند؛ قلب شبکهٔ بازی همین‌جاست."], { quest: "side_geometry_link" }),
  C("davinci", "لئوناردو داوینچی", "معجون‌ساز", "italy", 0, -4, 0xb08a4a, ["هر سه معجون امتحان شده‌اند. یکی‌اش را من خورده‌ام؛ کدام؟ نقاشی بعدی‌ام لو می‌دهد."], { quest: "side_davinci_potions" }),
  C("machiavelli", "ماکیاولی", "دشمن قسم‌خوردهٔ رونقی", "italy", 7, 0, 0x5e4a2e, ["رونقی؟ او دشمن قسم‌خوردهٔ من است. در کتاب بعدی‌ام فصلِ او را می‌نویسم."], { quest: "side_machiavelli_ronaghi" }),
  C("mehrdad_ronaghi", "مهرداد رونقی", "دشمن قسم‌خوردهٔ ماکیاولی", "italy", 11, 3, 0x8c6a4a, ["ماکیاولی؟ دقیقاً همان حسی را نسبت به او دارم. برو بهش بگو."] , { quest: "side_machiavelli_ronaghi" }),
  C("freddie_mercury", "فردی مرکوری", "کنسرت صحنه‌ای", "italy", -6, -8, 0xd4af37, ["«آیا ملکه‌ام؟» صحنه جوابش را هر شب عوض می‌کند؛ امشب تو ملکه‌ای!"], { quest: "side_freddie_concert" }),
  C("messi", "لیونل مسی", "پادشاه اسپانیا", "spain", 0, -6, 0x2e6e8c, ["با توپ می‌برد، با سکوت حکمرانی می‌کند."] , { quest: "side_spain_revolt" }),
  C("ronaldo", "کریستیانو رونالدو", "رهبر مخالفان اسپانیا", "portugal", 0, -4, 0xa02e2e, ["«سیو» را هم در سیاست امتحان می‌کنم؛ پرتغال جداست!"], { quest: "side_spain_revolt" }),
  C("george_bush", "جورج بوش", "امپراطور اسکاندیناوی", "scandinavia", 0, -8, 0x7a8a9c, ["سرما برایم بهانه‌ای برای عصبانی‌شدن است!"], { bossId: "george_bush" }),
  C("alexander", "الکساندر کبیر", "باس افق‌ها", "greece", 0, -8, 0x9c7a2e, ["هنوز افق بعدی را می‌خواهم... و افق بعدی تویی."], { bossId: "alexander" }),
  C("caesar", "ژولیوس سزار", "باس سنا", "rome", 0, -8, 0x8c2f39, ["حتی در بازی هم به سنا اعتماد ندارم. تو هم؟"], { bossId: "caesar" }),
  C("fidel_castro", "فیدل کاسترو", "نیمی از باس دونفره", "cuba", -3, -4, 0x3a6e4a, ["بحثمان عاشقانه است و حمله‌مان هماهنگ؛ با چه بیا بجنگ."], { bossId: "fidel_che" }),
  C("che_guevara", "چه گوارا", "نیمی از باس دونفره", "cuba", 3, -4, 0x6e8c3a, ["هر فاز نوبت یکی‌مان برای حمله است."] , { bossId: "fidel_che" }),
  // USA
  C("barack_obama", "باراک اوباما", "باس چندمرحله‌ای آمریکا", "usa", 0, -10, 0x2e4a7a, ["نطقم را شروع می‌کنم... و در فاز دوم، چهرهٔ واقعی‌ام در جهان فانتزی بازی آشکار می‌شود."], { bossId: "obama" }),
  C("donald_trump", "دونالد ترامپ", "معما و شرط‌بندی خیالی", "usa", 8, -4, 0xd97b29, ["معمای من را حل کن، سکه‌ات بیشتر می‌شود. هیچ پولی واقعی نیست؛ فقط اعتباره. اعتبار هم واقعی نیست، ولی حس خوبی دارد."], { quest: "side_trump_bet" }),
  C("joe_biden", "جو بایدن", "راهزن خواب‌آلود و کلاهبردار", "usa", -8, 2, 0x8c8c7a, ["راهزن خواب‌آلودم... وسط سرقت خوابم برد... چی می‌گفتی؟"], { quest: "side_charlie_biden", sleeping: true }),
  C("zuckerberg", "مارک زاکربرگ", "مرموز؛ اعتماد می‌کنی؟", "usa", 12, -8, 0x3a3a4a, ["می‌دانم امید دانا کجاست. اعتماد می‌کنی؟ من هم نمی‌دانم باید بکنی یا نه؛ همین جالبش می‌کند."], { quest: "side_zuckerberg_trust", hooded: true }),
  C("mrbeast", "مستربیست", "ثروتمندترین اشراف‌زادهٔ جهان", "usa", -12, -6, 0xe0c33c, ["چالش! کی بیشتر در یک اتاق می‌ماند؟ جایزه‌اش یک اجرای خنده‌دار در تاریخ بازی است."], { quest: "side_mrbeast_challenge" }),
  C("kanye_west", "کانیه وست", "بردهٔ قرارداد کهنهٔ موسیقی", "usa", -5, 8, 0xb0a090, ["بردگی‌ام قراردادی و خیالی است؛ بند آزادی‌ام را پیدا کن و آزادم کن."], { quest: "side_kanye_contract" }),
  C("charlie_kirk", "چارلی کرک", "خروج داستانی خیالی از قصه", "usa", 5, 8, 0x9c5a2e, ["در این خط داستانی خیالی، قرار است با بایدن درگیر شوم و بعد از داستان کنار بروم. (خروج داستانی درون بازی، نه ادعای واقعی)"], { quest: "side_charlie_biden" }),
  C("andrew_tate", "اندرو تیت", "مینی‌باس؛ شکست با عقل جمعی", "usa", -14, -12, 0x2e2e2e, ["بلند بلند حرف می‌زنم تا کسی فکر نکند!"], { bossId: "andrew_tate" }),
];

export const ITEMS = {
  bread_meal: { name: "نان گرم", kind: "consumable", heal: 40, price: 25 },
  healing_tea: { name: "چای آرامش", kind: "consumable", heal: 65, price: 45 },
  dio_anthem: { name: "سرود دیو", kind: "consumable", heal: 100, price: 120 },
  old_memory: { name: "خاطره کهنه", kind: "material", price: 60 },
  unsweetened_cookie: { name: "شیرینی بدون شکر", kind: "quest", price: 0 },
  letter_of_passage: { name: "نامهٔ عبور از دریا", kind: "quest", price: 0 },
  synth_keyboard: { name: "کیبورد سینتی‌سایزر", kind: "quest", price: 0 },
  testament_key: { name: "کلید وصیت‌نامه", kind: "quest", price: 0 },
};

const P = (id, name, tel, kind = "normal", mult = 1.0, hint = "") => ({
  id, name, telegraph: tel, kind, damageMult: mult,
  hint: hint || { heavy: "جاخالی بهترین انتخاب است!", fast: "دفاع کن؛ این ضربه تند است.", feint: "اول بررسی دشمن کن؛ فریب می‌دهد!", dot: "سریع تمامش کن یا ترمیم بزن.", special: "الگوی ویژه را از اخطار بخوان." }[kind] || "حمله کن و ریتم را نگه دار.",
});
const std = (id, n) => [
  P(`${id}_hit`, `ضربهٔ ${n}`, "دستش را برای یک ضربهٔ تمیز بالا برد.", "normal", 1),
  P(`${id}_heavy`, `ضربهٔ سنگین ${n}`, "پایش را در خاک کاشت؛ این یکی سنگین است!", "heavy", 1.6),
  P(`${id}_fast`, `ضربه‌های تند ${n}`, "دست‌هایش تار شدند؛ پشت سر هم می‌آید!", "fast", 0.85),
];
const E = (id, name, desc, kind, lvl, hp, atk, def, xp, cur, zone, patterns, phases = [], drops = [], flee = 0.7, ally = null) =>
  ({ id, name, desc, kind, level: lvl, maxHp: hp, attack: atk, defense: def, xp, currency: cur, zone, patterns, phases, drops, fleeChance: flee, allyId: ally });

export const ENEMIES = {};
function addE(def) { ENEMIES[def.id] = def; }

for (const [id, name, desc, lvl, hp, atk, def, xp, cur, zone, drops] of [
  ["road_bandit", "راهزن جاده", "راهزن تازه‌کار ایران", 1, 45, 6, 1, 30, 20, "persia", ["old_memory"]],
  ["wild_dog", "سگ وحشی دشت", "عاشق تعقیب است", 1, 38, 7, 0, 25, 8, "persia", ["bread_meal"]],
  ["temple_guard", "نگهبان معبد", "نگهبان ساکت هند", 3, 85, 10, 3, 55, 35, "india", ["healing_tea"]],
  ["sand_scorpion", "عقرب شن", "در شن پنهان می‌شود", 3, 68, 11, 1, 50, 22, "india", ["bread_meal"]],
  ["caravan_raider", "غارتگر کاروان", "در تاریکی تعقیب می‌کند", 3, 78, 11, 2, 55, 40, "arabia", ["old_memory"]],
  ["dune_hound", "سگ تپه‌های شنی", "از باد تندتر می‌دود", 4, 72, 12, 1, 55, 18, "arabia", ["bread_meal"]],
  ["pyramid_guard", "نگهبان هرم", "هزار سال است سر پست است", 4, 98, 12, 4, 65, 45, "egypt", ["old_memory"]],
  ["ronin_duelist", "رونین دوئل‌زن", "شمشیرزن بی‌استاد ژاپن", 5, 105, 14, 3, 75, 50, "japan", ["old_memory"]],
  ["paper_shikigami", "شیکیگامی کاغذی", "کاغذی که یاد گرفته بجنگد", 5, 72, 13, 1, 65, 28, "japan", ["bread_meal"]],
  ["meat_thug", "اوباش مافیای گوشت", "نوچهٔ آریا کئوکسر", 6, 125, 15, 4, 85, 60, "poland", ["bread_meal"]],
  ["winter_wolf", "گرگ زمستان", "گرگ سرد لهستان", 6, 108, 16, 2, 80, 32, "poland", ["old_memory"]],
  ["opera_ghost", "شبح اپرا", "از باکس اپرا بیرون آمده", 7, 115, 16, 3, 95, 55, "austria", ["healing_tea"]],
  ["valve_knight", "شوالیهٔ شیر", "نگهبان شیرهای بخار وین", 7, 135, 15, 6, 95, 62, "austria", ["old_memory"]],
  ["bakery_guard", "نگهبان شیرینی‌فروشی", "ورودی شیرینی را محافظت می‌کند", 7, 118, 14, 5, 90, 45, "france", ["unsweetened_cookie"]],
  ["roof_gargoyle", "گارگویل بام", "مجسمه‌ای که پرواز می‌کند", 8, 125, 17, 5, 100, 52, "france", ["old_memory"]],
  ["gondolier", "دوئل‌زن گوندولار", "قایقران شمشیرزن ونیز", 8, 130, 18, 4, 105, 65, "italy", ["healing_tea"]],
  ["marble_soldier", "سرباز مرمرین", "از موزه فرار کرده", 8, 145, 17, 7, 105, 55, "italy", ["old_memory"]],
  ["matador", "شاگرد ماتادور", "در میدان اسپانیا تمرین می‌کند", 8, 135, 19, 4, 110, 70, "spain", ["bread_meal"]],
  ["flamenco_blade", "تیغهٔ فلامنکو", "با ریتم حمله می‌کند", 9, 125, 20, 3, 115, 62, "spain", ["old_memory"]],
  ["rebel_sailor", "ملوان شورشی", "یار رونالدو در بندر", 9, 145, 19, 5, 120, 70, "portugal", ["healing_tea"]],
  ["frost_berserk", "برسرک یخی", "از سرما نیرو می‌گیرد", 10, 175, 22, 6, 140, 90, "scandinavia", ["healing_tea"]],
  ["ice_wolf", "گرگ یخی", "سکوتش از حمله‌اش سردتر است", 10, 155, 23, 4, 130, 62, "scandinavia", ["old_memory"]],
  ["hoplite", "نیزه‌زن هاپلیت", "سرباز منظم یونان", 10, 170, 22, 7, 145, 85, "greece", ["old_memory"]],
  ["legionary", "لژیونر", "نظم رومی، ضربهٔ رومی", 11, 185, 23, 8, 155, 95, "rome", ["old_memory"]],
  ["cigar_guard", "نگهبان سیگاربرگ", "در مزرعه‌های کوبا کشیک می‌دهد", 12, 195, 25, 6, 170, 110, "cuba", ["healing_tea"]],
  ["highway_bandit", "راهزن بزرگراه", "در بزرگراه خاطره کمین می‌کند", 13, 215, 27, 7, 190, 130, "usa", ["old_memory"]],
  ["neon_duelist", "دوئل‌زن نئونی", "زیر نور شهر می‌جنگد", 13, 200, 28, 6, 185, 120, "usa", ["old_memory"]],
]) addE(E(id, name, desc, "enemy", lvl, hp, atk, def, xp, cur, zone, std(id, name), [], drops));

// Bosses (phases: threshold = hp fraction at/below which the phase starts)
addE(E("jesus_first", "عیسی — اولین باس", "بر آب راه می‌رود، نان زیاد می‌کند و دیو کنارت می‌جنگد. صحنه نمادین و لحن طنز محترمانه.", "boss", 1, 120, 8, 2, 120, 80, "persia", [
  P("water_walk", "گام بر آب", "بر سطح آب گام برداشت؛ موج‌ها کنار رفتند.", "normal", 1),
  P("bread_rain", "باران نان", "دست‌هایش را گشود؛ نان‌ها مثل تگرگ فرود آمدند!", "fast", 0.9),
  P("calm_wave", "موج آرامش", "دریاچه آرام شد... و بعد موج برگشت.", "heavy", 1.5),
], [{ name: "فاز دوم: موعظه", threshold: 0.5, dialogue: "عیسی: «یک مبارزهٔ دیگر؟ خیلی خب، این یکی را دوست دارم.»", patterns: [
  P("bread_rain2", "باران نان دوبرابر", "این بار نان‌ها شعله‌های کوچک داشتند!", "fast", 1),
  P("water_heavy", "موج سنگین", "آب زیر پاهایت بالا آمد.", "heavy", 1.7),
] }], ["bread_meal", "dio_anthem"], 0.1, "dio"));

addE(E("river_serpent", "مار نیل", "در آب نیل می‌چرخد؛ کنار زدنش راه موسی را باز می‌کند.", "miniboss", 4, 160, 12, 3, 130, 70, "egypt", [
  P("bite", "گاز نیلی", "سرش از آب بیرون آمد.", "normal", 1),
  P("coil", "پیچش سنگین", "دورش پیچید؛ سنگین است، جاخالی!", "heavy", 1.6),
  P("splash", "پاشش تند", "آب را مثل تیغ پاشید.", "fast", 0.9),
], [], ["letter_of_passage"], 0.3));

addE(E("buddha", "بودا — مینی‌باس", "مینی‌باس سکوت؛ آرام‌تر بزن تا نرمی‌اش خسته شود.", "miniboss", 4, 160, 12, 4, 140, 90, "india", [
  P("palm", "هل دادن کف‌دست", "کف دستش را آرام جلو آورد.", "normal", 1),
  P("still", "سکون سنگین", "چنان بی‌حرکت ماند که نوبتت را هم گرفت؛ بعد ضربه زد.", "heavy", 1.6),
  P("lotus", "ضربهٔ نیلوفر", "گلبرگ‌ها تیز شدند و چرخیدند — تند!", "fast", 0.85),
], [], ["healing_tea"], 0.35));

addE(E("bach", "باخ — باس فوگ‌ها", "فوگش را مثل الگوی حمله یاد بگیر: تم، پاسخ، وارونگی.", "boss", 7, 270, 17, 5, 260, 160, "austria", [
  P("theme", "تم اصلی فوگ", "باخ تم را نواخت؛ الگو از این‌جا شروع می‌شود.", "normal", 1),
  P("answer", "پاسخ فوگ", "پاسخ نیم‌ضرب دیرتر آمد ولی سنگین‌تر بود.", "heavy", 1.6),
  P("run", "فرار نت‌ها", "نت‌ها تند و پشت سر هم آمدند!", "fast", 0.9),
], [{ name: "فاز دوم: وارونگی", threshold: 0.5, dialogue: "باخ: «حالا تم را وارونه می‌نوازم؛ تو هم جای جاخالی و دفاع را عوض کن.»", feintChance: 0.15, patterns: [
  P("inv_theme", "تم وارونه", "تم برعکس شد؛ جای دفاع و جاخالی عوض می‌شود.", "fast", 1),
  P("inv_heavy", "ضربهٔ وارونهٔ سنگین", "از پشت نت‌ها آمد.", "heavy", 1.8),
] }], ["synth_keyboard"], 0.1));

addE(E("ebi", "ابی — باس فرعی", "صدایی که دیوارها را می‌لرزاند؛ فقط در سکوت بین نت‌ها نزدیک شو.", "boss", 6, 245, 16, 4, 240, 150, "persia", [
  P("high_note", "نت بلند", "نفسی عمیق کشید... این یکی بلند است!", "heavy", 1.5),
  P("echo", "موج پژواک", "صدایش کوبید و برگشت.", "normal", 1.1),
  P("whisper", "برش زمزمه", "زمزمه‌اش مثل تیغ بود — سریع و بی‌صدا.", "fast", 0.9),
], [], ["dio_anthem"], 0.1));

addE(E("hawking", "استیون هاوکینگ — حاکم شهر زمان", "با ماشین زمان شهری را گرفته؛ بدی‌اش فقط از استبداد و ماشین زمانش است.", "boss", 9, 350, 20, 6, 380, 260, "persia", [
  P("slow_time", "کند کردن زمان", "ساعت‌ها کند شدند؛ ضربهٔ بعدی سنگین است.", "heavy", 1.6),
  P("gravity", "چاه گرانش", "همه‌چیز به یک نقطه کشیده شد؛ تو هم.", "normal", 1.2),
  P("paradox", "گلولهٔ پارادوکس", "از آینده شلیک کرد؛ سریع آمد، از پشت!", "fast", 0.95),
], [{ name: "فاز دوم: خط زمانی شکسته", threshold: 0.45, dialogue: "هاوکینگ: «این خط زمانی را من ساختم؛ حالا هر دویمان در آن گیر کرده‌ایم.»", feintChance: 0.25, patterns: [
  P("loop", "ضربهٔ حلقه‌ای", "حمله‌اش را قبلاً دیده‌ای... یا داری دوباره می‌بینیش؟", "feint", 1.3),
  P("singularity", "تکینگی", "همهٔ قوانین شکست؛ سنگین‌ترین ضربه.", "heavy", 2),
] }], ["old_memory"], 0.1));

addE(E("mossadegh_dracula", "مصدق — دراکولا", "دراکولای قانون اساسی؛ شب‌ها بیدار است تا تبصره‌ها را مهر کند.", "boss", 9, 330, 19, 5, 360, 240, "austria", [
  P("fang", "گاز نیش", "نیش‌هایش برق زدند.", "normal", 1.1),
  P("mist", "فرم مه", "در مه حل شد؛ دفاع بهتر از جاخالی است.", "fast", 0.95),
  P("bats", "فراخوان قلعه", "از برج‌ها خفاش‌ها ریختند — سنگین و گروهی!", "heavy", 1.7),
], [{ name: "فاز دوم: سپیده‌دم قانون", threshold: 0.5, dialogue: "مصدق: «حتی دراکولا هم باید قانون را امضا کند.»", feintChance: 0.2, patterns: [
  P("dawn_fang", "نیش سپیده", "نورش کم شد اما نیشش تیزتر.", "feint", 1.4),
  P("seal", "ضربهٔ مُهر", "مُهر قلعه را مثل پتک فرود آورد.", "heavy", 1.9),
] }], ["healing_tea"], 0.1));

addE(E("alexander", "الکساندر کبیر", "هنوز افق بعدی را می‌خواهد؛ افق بعدی تویی.", "boss", 10, 410, 22, 7, 450, 320, "greece", [
  P("thrust", "نیزه‌زن", "نیزه‌اش مستقیم آمد.", "normal", 1.1),
  P("phalanx", "دیوار فالانکس", "صف نیزه‌ها جلو آمد؛ سنگین است.", "heavy", 1.7),
  P("charge", "یورش", "با اسبش تاخت؛ سریع و وحشی!", "fast", 1),
], [{ name: "فاز دوم: افق بی‌انتها", threshold: 0.5, dialogue: "الکساندر: «افق بعدی کجاست؟» — «همین‌جاست.»", feintChance: 0.2, patterns: [
  P("spear_rain", "باران نیزه", "نیزه‌ها حتی از آسمان افق آمدند.", "feint", 1.5),
  P("final_charge", "یورش نهایی", "آخرین یورشش؛ جاخالی کن یا تمام.", "heavy", 2),
] }], ["old_memory"], 0.1));

addE(E("caesar", "ژولیوس سزار", "حتی در بازی به سنا اعتماد ندارد؛ نظم لژیونش را بشکن.", "boss", 11, 440, 23, 8, 500, 360, "rome", [
  P("legion", "گام لژیون", "لژیون یک قدم جلو؛ ضربهٔ هماهنگ.", "normal", 1.1),
  P("trap", "تلهٔ سنا", "لبخند زد و دورت را گرفتند — سنگین!", "heavy", 1.8),
  P("orders", "فرمان‌های تند", "فرمان پشت فرمان؛ تند و بی‌وقفه.", "fast", 0.95),
], [{ name: "فاز دوم: ایدهای مارس", threshold: 0.45, dialogue: "سزار: «تو هم؟» — بله، حتی تو. این فاز فریب دارد.", feintChance: 0.3, patterns: [
  P("dagger", "خنجر فریب", "خنجری که دیدی واقعی نبود؛ دومی واقعی است.", "feint", 1.5),
  P("eagle", "سقوط عقاب", "نشان عقاب روم مثل پتک فرود آمد.", "heavy", 2),
] }], ["old_memory"], 0.1));

addE(E("george_bush", "جورج بوش — امپراطور اسکاندیناوی", "هرچه سردتر، عصبانی‌تر.", "boss", 10, 430, 23, 7, 470, 340, "scandinavia", [
  P("frost_shout", "فریاد یخی", "فریادش مهٔ یخ ساخت؛ سنگین است.", "heavy", 1.7),
  P("ice_axe", "تبر یخی", "تبرش چرخید و آمد.", "normal", 1.15),
  P("blizzard", "بوران برف", "بوران؛ تند و کورکننده.", "fast", 0.9),
], [], ["healing_tea"], 0.1));

addE(E("fidel_che", "فیدل و چه — باس دونفره", "بحثشان عاشقانه و حمله‌شان هماهنگ؛ فازها دست‌به‌دست می‌شوند.", "boss", 12, 530, 24, 8, 600, 450, "cuba", [
  P("speech", "سخنرانی فیدل", "فیدل سخنرانی کرد؛ وسطش چه حمله کرد!", "normal", 1.15),
  P("che_charge", "یورش چه", "چه با موتورش تاخت — سنگین و سریع.", "heavy", 1.7),
  P("duo", "ترکیب دونفره", "حمله‌شان را هماهنگ کردند؛ پشت سر هم!", "fast", 1),
], [{ name: "فاز دوم: داستان عاشقانه", threshold: 0.5, dialogue: "فیدل و چه با هم تصمیم گرفتند بجنگند؛ قلب‌شان یک ریتم دارد.", feintChance: 0.2, patterns: [
  P("heart", "ترکیب قلب", "هم‌زمان حمله کردند؛ دفاع کن.", "feint", 1.6),
  P("revolution", "انقلاب نهایی", "آخرین سخنرانی؛ آخرین یورش.", "heavy", 2),
] }], ["dio_anthem"], 0.1));

addE(E("obama", "باراک اوباما — باس چندمرحله‌ای", "فاز اول رئیس‌جمهورِ باس؛ فاز دوم چهرهٔ واقعی‌اش در جهان فانتزی بازی آشکار می‌شود (پیچش داستانی درون بازی).", "boss", 13, 570, 25, 8, 650, 500, "usa", [
  P("address", "نطق ریاست‌جمهوری", "نطقش را شروع کرد؛ کلماتش مثل ضربه فرود آمدند.", "normal", 1.1),
  P("drone", "حملهٔ پهپادی", "از آسمان سیگنال گرفت؛ سنگین است، جاخالی کن!", "heavy", 1.8),
  P("news", "چرخهٔ خبر", "حمله‌ها مثل تیترهای خبری پشت سر هم آمدند.", "fast", 1),
], [{ name: "فاز دوم: چهرهٔ واقعی", threshold: 0.5, dialogue: "در جهان فانتزی بازی، نقاب افتاد: اوباما همان اسامه بوده است. حالا الگو فریب‌کارانه‌تر است.", feintChance: 0.35, patterns: [
  P("hidden", "ضربهٔ پنهان", "از تاریکی ضربه زد؛ اول بررسی کن، بعد دفاع.", "feint", 1.6),
  P("cave", "یورش غار", "از دل تاریکی یورش آورد — سنگین‌ترین ضربه‌اش.", "heavy", 2.1),
  P("shadow", "بوران سایه", "سایه‌ها حمله کردند؛ تند و بی‌رحم.", "fast", 1.1),
] }], ["old_memory"], 0.1));

addE(E("andrew_tate", "اندرو تیت — مینی‌باس", "با همکاری زنان و عقل جمعی شکست می‌خورد و با پیامدهای رفتارش روبه‌رو می‌شود.", "miniboss", 12, 390, 22, 6, 420, 300, "usa", [
  P("brag", "خودستایی پرسر و صدا", "بلند بلند حرف زد؛ ضربه‌اش هم بلند بود.", "normal", 1.1),
  P("bully", "یورش قلدر", "مثل قلدرها هجوم آورد — سنگین و بی‌فکر.", "heavy", 1.7),
  P("ego", "بوران ایگو", "غرورهایش را مثل مشت پرت کرد؛ تند!", "fast", 1),
], [{ name: "فاز دوم: روبه‌رو شدن با پیامدها", threshold: 0.4, dialogue: "با عقل جمعی عقب رانده شد؛ حالا با پیامدهای رفتار خودش روبه‌رو می‌شود.", feintChance: 0.2, patterns: [
  P("consequence", "ضربهٔ پیامد", "پیامدهای کارهایش برگشتند؛ این بار فراری نیست.", "feint", 1.5),
  P("final_ego", "ایگوی آخر", "آخرین تلاشش برای بلند حرف زدن.", "heavy", 1.9),
] }], ["old_memory"], 0.2));

addE(E("omid_dana", "امید دانا — دشمن نهایی", "کسی که شاهزاده را گروگان گرفته و وصیت‌نامه را دزدیده. همهٔ فازهای بازی در مبارزه با او جمع شده‌اند.", "final", 15, 760, 28, 10, 1200, 1000, "persia", [
  P("shred", "پاره‌کردن وصیت‌نامه", "صفحه‌ای از وصیت‌نامه را پاره کرد؛ کلمات مثل تیغ پریدند.", "normal", 1.2),
  P("court_laugh", "خندهٔ دربار", "دلقکش خندید و او از خنده نیرو گرفت؛ سنگین است!", "heavy", 1.8),
  P("hostage", "تهدید گروگان", "شاهزاده را سپر کرد؛ حمله‌ات را بی‌فکر نکن.", "fast", 1),
], [
  { name: "فاز دوم: وصیت‌نامهٔ دوم", threshold: 0.6, dialogue: "امید دانا: «وصیت‌نامهٔ واقعی دست من است.» — نامجو دلقکش اولین بار جدی نگاهت کرد.", feintChance: 0.3, patterns: [
    P("false_page", "صفحهٔ جعلی", "صفحه‌ای جعلی پرت کرد؛ واقعی‌اش از پشت آمد.", "feint", 1.6),
    P("court_order", "فرمان دربار", "فرمان حمله صادر شد؛ همه‌جانبه و سنگین.", "heavy", 2),
  ] },
  { name: "فاز نهایی: آخرین آرمین", threshold: 0.25, dialogue: "آرمین نوابی وارد شد تا نجات شاهزاده را از تو بدزدد؛ امید میان دو رقیب گیر کرد. حالا تو انتخاب آخر را می‌کنی.", feintChance: 0.35, patterns: [
    P("double_cross", "دوبرزنی", "امید و آرمین هر دو حمله کردند؛ الگوها یکی نیستند.", "feint", 1.8),
    P("final_testament", "وصیت‌نامهٔ نهایی", "آخرین برگه را بلند کرد؛ سنگین‌ترین ضربهٔ بازی.", "heavy", 2.3),
  ] },
], ["testament_key", "dio_anthem"], 0.05));

export function getEnemy(id) { return ENEMIES[id]; }
export function enemiesInZone(zoneId) { return Object.values(ENEMIES).filter(e => e.zone === zoneId && e.kind === "enemy"); }

// ---- Quests: steps talk|battle|choice|rest|collect ----
const S = (kind, target = "", text = "", options = [], qty = 1) => ({ kind, target, text, options, qty });
export const QUESTS = [
  { id: "main_prologue", title: "وصیت‌نامه", giver: "hichkas", kind: "main", xp: 40, currency: 30, items: ["bread_meal"], desc: "هیچکس وصیت‌نامه را می‌دهد و از Convergence می‌گوید.", steps: [S("talk", "hichkas", "با هیچکس صحبت کن (دهکدهٔ ایران)"), S("rest", "", "در آتش‌بانی استراحت کن")] },
  { id: "main_first_boss", title: "اولین باس", giver: "dio", kind: "main", xp: 120, currency: 80, items: ["dio_anthem"], achievement: "اولین باس", desc: "دیو کنارت می‌جنگد؛ اولین باس را شکست بده.", steps: [S("talk", "dio", "با دیو صحبت کن"), S("battle", "jesus_first", "اولین باس را شکست بده (کنار کلیسای دهکده)")] },
  { id: "main_sea_passage", title: "عبور از دریا", giver: "moses", kind: "main", xp: 150, currency: 100, items: ["letter_of_passage"], achievement: "دریا باز شد", desc: "ماموریت موسی در مصر؛ مار نیل را کنار بزن، نامهٔ عبور بگیر، پل اروپا باز می‌شود.", steps: [S("talk", "moses", "پیش موسی برو (مصر)"), S("battle", "river_serpent", "مار نیل را شکست بده"), S("talk", "moses", "نامهٔ عبور را از موسی بگیر")] },
  { id: "main_europe_war", title: "جنگ بزرگ اروپا و ژاپن", giver: "nima_shirpour", kind: "main", xp: 200, currency: 150, achievement: "موضع جنگ", desc: "نیما چنگیز را برکنار و از لهستان به اروپا حمله می‌کند؛ تو مجبور نیستی به هیچ طرف بپیوندی.", steps: [S("talk", "nima_shirpour", "با نیما صحبت کن (ژاپن)"), S("talk", "genghis_khan", "چنگیزِ خوابیده را ببین"), S("choice", "", "در جنگ اروپا چه موضعی می‌گیری؟", [["support_europe", "از اروپا دفاع کن"], ["support_japan", "از ژاپن حمایت کن"], ["work_for_peace", "برای صلح میانجی‌گری کن"], ["stay_neutral", "بی‌طرف بمان"]])] },
  { id: "main_rescue_prince", title: "نجات شاهزاده", giver: "armin_navabi", kind: "main", xp: 500, currency: 400, items: ["testament_key"], achievement: "شاهزاده نجات یافت", desc: "شاهزاده دست امید داناست. با آرمین و نامجو صحبت کن، دروازهٔ قلعه باز می‌شود؛ امید دانا را شکست بده.", steps: [S("talk", "armin_navabi", "با آرمین صحبت کن (ایران)"), S("talk", "mohsen_namjoo", "راز دلقک دربار را بشنو (ژاپن)"), S("battle", "omid_dana", "امید دانا را در قلعه‌اش شکست بده")] },
  { id: "side_sandy", title: "شیرینی بدون شکر", giver: "sandy", kind: "side", xp: 110, currency: 70, achievement: "حقیقت سندی", desc: "صحنهٔ شیرینی‌فروشی لینکلن در پاریس؛ شوخی آغاز است، عمق داستان پایانش.", steps: [S("talk", "abraham_lincoln", "صحنهٔ لینکلن را ببین (پاریس)"), S("talk", "sandy", "با سندی صحبت کن"), S("collect", "unsweetened_cookie", "یک شیرینی بدون شکر برای سندی ببر (نگهبان شیرینی‌فروشی پاریس)", [], 1)] },
  { id: "side_make_him_laugh", title: "او را بخندان", giver: "ruhollah_khomeini", kind: "side", xp: 80, currency: 50, achievement: "تقریباً خندید", desc: "روح‌الله خمینی همیشه اخموست؛ شوخی بگو.", steps: [S("choice", "", "یک شوخی بگو:", [["joke_cat", "«چرا گربه لپ‌تاپ را دوست ندارد؟ چون ماوسش را از دست داد!»"], ["joke_book", "«کتاب‌ها چرا غمگین شدند؟ پر از برگ‌های افتاده بودند.»"], ["joke_dio", "«دیو گفت چرا هورن می‌زنی؟ گفت اخبار بد را باید بلند گفت.»"]]), S("choice", "", "باز تلاش کن:", [["joke_self", "«آمدم تو را بخندانم، نه اینکه خودم اخمو شوم؛ ولی تقریباً دارم موفق می‌شوم.»"], ["joke_silence", "سکوت کن؛ شاید سکوت بلندتر از شوخی باشد."]])] },
  { id: "side_never_found", title: "مجتبیِ همیشه غایب", giver: "mojtaba_khamenei", kind: "side", xp: 30, currency: 20, achievement: "هیچ‌وقت پیداش نکردی", desc: "در هر کشور یک صندلی خالی؛ پیدایش نمی‌کنی و همین داستان است.", steps: [S("talk", "mojtaba_khamenei", "سراغ صندلی خالی مجتبی را بگیر")] },
  { id: "side_reza_shah_city", title: "شهری که هاوکینگ گرفت", giver: "reza_shah", kind: "side", xp: 220, currency: 160, desc: "به رضا شاه کمک کن شهر را از حاکم ماشینِ زمان پس بگیرد.", steps: [S("talk", "reza_shah", "با رضا شاه صحبت کن"), S("battle", "hawking", "استیون هاوکینگ را شکست بده")] },
  { id: "side_trainers", title: "مدرسان افسانه‌ای", giver: "tesla", kind: "side", xp: 120, currency: 60, achievement: "خوب تربیت شدی", desc: "تسلا، نیوتن و زرتشت در ایران؛ انیشتین در اتریش. نزدیک هرکدام E بزن و آموزش بگیر.", steps: [S("train", "strength", "آموزش قدرت از تسلا"), S("train", "defense", "آموزش دفاع از نیوتن"), S("train", "faith", "آموزش ایمان از زرتشت"), S("train", "intellect", "آموزش هوش از انیشتین (اتریش)")] },
  { id: "side_trump_bet", title: "معمای ترامپ و شرط‌بندی خیالی", giver: "donald_trump", kind: "side", xp: 70, currency: 90, achievement: "برد بزرگلی", desc: "معما + شرط‌بندی صرفاً خیالی با سکهٔ خاطره (هیچ پول واقعی‌ای نیست).", steps: [S("choice", "", "ترامپ: «من بهترین حدس‌زن تاریخم». کدام جمله عجیب واقعیِ اوست؟", [["q_wall", "«دیوار بزرگی می‌سازیم، خیلی بزرگ!»"], ["q_moon", "«ماه از زمین ساخته شده، چون نگاه کردم.»"], ["q_bigly", "«این معامله خیلی بزرگلی (bigly) است.»"]])] },
  { id: "side_beethoven_synth", title: "سینتی‌سایزر بتهوون", giver: "beethoven", kind: "side", xp: 180, currency: 120, items: ["synth_keyboard"], desc: "باخ کیبورد را نگه داشته؛ اول باخ، بعد اجرا.", steps: [S("battle", "bach", "باخ را شکست بده"), S("talk", "beethoven", "کیبورد را به بتهوون برگردان")] },
  { id: "side_davinci_potions", title: "سه معجون داوینچی", giver: "davinci", kind: "side", xp: 60, currency: 40, desc: "یکی از سه معجون را انتخاب کن؛ داوینچی خودش می‌داند کدام.", steps: [S("choice", "", "کدام معجون؟", [["potion_red", "قرمز — بوی توت‌فرنگی و ریسک"], ["potion_blue", "آبی — بوی دریا و آرامش"], ["potion_green", "سبز — بوی لابراتوار و کنجکاوی"]])] },
  { id: "side_reading_with_muhammad", title: "همراهی در آموختن خواندن", giver: "muhammad", kind: "side", xp: 160, currency: 80, achievement: "اولین واژه", desc: "ماموریتی محترمانه و نمادین: خواندن بیاموز تا جبرئیل با نور بیاید.", steps: [S("talk", "muhammad", "در نورِ عربستان صحبت کن (صحنه نمادین)"), S("collect", "old_memory", "۳ خاطرهٔ کهنه از جاده‌ها جمع کن", [], 3), S("talk", "muhammad", "اولین واژه را با هم مرور کنید")] },
  { id: "side_praise_contest", title: "مسابقهٔ مدح", giver: "imam_ali", kind: "side", xp: 70, currency: 50, achievement: "بهترین مدح", desc: "با امام علی رقابت کن که چه کسی بهتر از محمد تعریف می‌کند.", steps: [S("choice", "", "مدح خودت را انتخاب کن:", [["praise_poor", "«او بهترین است.» (کوتاه)"], ["praise_poem", "«نامش در باد می‌وزد و باد هم ادب می‌کند.»"], ["praise_rhyme", "«اگر مدح درخت بود، او باغ بود.»"]])] },
  { id: "side_andrew_tate", title: "عقل جمعی", giver: "andrew_tate", kind: "side", xp: 190, currency: 140, desc: "مینی‌باس زن‌ستیز؛ با همکاری زنان شکستش بده.", steps: [S("talk", "andrew_tate", "حرف‌هایش را بشنو"), S("battle", "andrew_tate", "با عقل جمعی شکستش بده")] },
  { id: "side_charlie_biden", title: "درگیری خیالی چارلی و بایدن", giver: "charlie_kirk", kind: "side", xp: 70, currency: 50, desc: "در خط داستانی خیالی بازی، چارلی با بایدن درگیر می‌شود و از داستان کنار می‌رود.", steps: [S("talk", "charlie_kirk", "چارلی را ببین (آمریکا)"), S("talk", "joe_biden", "بایدنِ خواب‌آلود وسط حرف خوابش برد")] },
  { id: "side_freddie_concert", title: "کنسرت فردی مرکوری", giver: "freddie_mercury", kind: "side", xp: 65, currency: 45, achievement: "مهمان کنسرت", desc: "وارد کنسرت شو و شوخی صحنه‌ای او را بشنو.", steps: [S("talk", "freddie_mercury", "به کنسرت فردی برو (ایتالیا)")] },
  { id: "side_yaghmaei_guitar", title: "گیتار گمشدهٔ یغمایی", giver: "kourosh_yaghmaei", kind: "side", xp: 150, currency: 90, desc: "ابی راه را بسته؛ اول ابی، بعد گیتار.", steps: [S("battle", "ebi", "ابی را شکست بده"), S("talk", "kourosh_yaghmaei", "گیتار را پس بده")] },
  { id: "side_farshid_quake", title: "زلزلهٔ نمایشی فرشید", giver: "farshid", kind: "side", xp: 60, currency: 40, desc: "فرشید و حسین شهیدی؛ فقط شاهد لرزش امن باش.", steps: [S("talk", "farshid", "پیش فرشید برو (هند)"), S("talk", "hossein_shahidi", "گزارش حسین را بشنو")] },
  { id: "side_geometry_link", title: "هندسهٔ اتصال", giver: "damon_barzo", kind: "side", xp: 50, currency: 30, achievement: "متصل شدی", desc: "دامون برزو شبکهٔ بازیکنان را وصل می‌کند.", steps: [S("talk", "damon_barzo", "نقشهٔ هندسی دامون را ببین (پاریس)")] },
  { id: "side_freud_items", title: "خواب‌های فروید", giver: "freud", kind: "side", xp: 55, currency: 35, items: ["old_memory"], desc: "خوابت را برای فروید تعریف کن، آیتم جادویی بگیر.", steps: [S("talk", "freud", "با فروید صحبت کن (اتریش)")] },
  { id: "side_kanye_contract", title: "قرارداد کهنهٔ وست", giver: "kanye_west", kind: "side", xp: 60, currency: 40, achievement: "قرارداد شکست", desc: "بند آزادی کانیه را پیدا کن و آزادش کن.", steps: [S("talk", "kanye_west", "قرارداد را با او بخوان (آمریکا)")] },
  { id: "side_zuckerberg_trust", title: "اعتماد به زاکربرگ؟", giver: "zuckerberg", kind: "side", xp: 50, currency: 30, desc: "او می‌داند امید دانا کجاست؛ اعتماد می‌کنی؟", steps: [S("choice", "", "زاکربرگ: «می‌دانم امید دانا کجاست». اعتماد می‌کنی؟", [["trust_him", "اعتماد کن و سرنخ را بگیر"], ["dont_trust", "اعتماد نکن؛ خودت بررسی کن"]])] },
  { id: "side_ali_daei_trade", title: "معاملهٔ علی دایی", giver: "ali_daei", kind: "side", xp: 45, currency: 85, desc: "تاجر ایرانی بهترین معامله‌اش را پیشنهاد می‌دهد.", steps: [S("talk", "ali_daei", "با علی دایی معامله کن")] },
  { id: "side_mrbeast_challenge", title: "چالش مستربیست", giver: "mrbeast", kind: "side", xp: 55, currency: 75, desc: "ثروتمندترین اشراف‌زادهٔ جهان چالش می‌دهد.", steps: [S("talk", "mrbeast", "وارد چالش شو (آمریکا)")] },
  { id: "side_aria_meat", title: "مافیای گوشت", giver: "aria_keoxer", kind: "side", xp: 50, currency: 45, desc: "غذای مافیا را بچش، صورتحساب را نه.", steps: [S("talk", "aria_keoxer", "پیش آریا برو (لهستان)")] },
  { id: "side_spain_revolt", title: "تاج مسی، پرچم رونالدو", giver: "ronaldo", kind: "side", xp: 80, currency: 60, desc: "مسی پادشاه اسپانیاست و رونالدو انقلاب پرتغال را رهبری می‌کند.", steps: [S("talk", "messi", "با پادشاه مسی صحبت کن (اسپانیا)"), S("talk", "ronaldo", "با رونالدو صحبت کن (پرتغال)")] },
  { id: "side_machiavelli_ronaghi", title: "ماکیاولی و رونقی", giver: "machiavelli", kind: "side", xp: 60, currency: 45, desc: "دشمنان قسم‌خورده؛ میانجی می‌شوی یا تماشا؟", steps: [S("talk", "machiavelli", "حرف ماکیاولی را بشنو (ایتالیا)"), S("talk", "mehrdad_ronaghi", "جواب رونقی را هم بشنو")] },
];

export function getQuestById(id) { return QUESTS.find(q => q.id === id); }

export const SKILLS = {
  power_strike: { name: "ضربهٔ قدرتمند", cost: 25, desc: "۱۶۰٪ آسیب" },
  shield_wall: { name: "دیوار سپر", cost: 20, desc: "دفاع قوی + ترمیم کم (نیوتن)" },
  mind_bolt: { name: "پرتوی ذهن", cost: 25, desc: "آسیب هوش، عبور از دفاع (انیشتین)" },
  prayer_of_dawn: { name: "دعای سحر", cost: 30, desc: "ترمیم بر پایهٔ ایمان (زرتشت)" },
  tesla_overcharge: { name: "شارژ تسلا", cost: 35, desc: "ضربهٔ سنگین + شوک (تسلا)" },
  rally: { name: "انگیزش", cost: 20, desc: "ضربهٔ روحیه‌ای به دشمن" },
};
