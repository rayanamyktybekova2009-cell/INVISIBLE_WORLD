"""Database initialization and idempotent Kyrgyzstan regions & Solution Center seeding.

NOTE: Never generates fake user accessibility reports.
"""
import json
from sqlalchemy.orm import Session

from config import settings
from mysite.database.db import Base, SessionLocal, engine
from mysite.database.models import Country, Region, Solution


KYRGYZSTAN_COUNTRY = {
    "code": "KG",
    "name_ky": "Кыргыз Республикасы",
    "name_ru": "Кыргызская Республика",
    "name_en": "Kyrgyz Republic",
    "center_lat": 41.2044,
    "center_lng": 74.7661,
    "default_zoom": 7,
    "is_active": True,
}

KYRGYZSTAN_REGIONS = [
    {"id": "bishkek", "country_code": "KG", "name_ky": "Бишкек шаары", "name_ru": "г. Бишкек", "name_en": "Bishkek", "center_lat": 42.8746, "center_lng": 74.5698, "zoom": 12, "sort_order": 1},
    {"id": "osh_city", "country_code": "KG", "name_ky": "Ош шаары", "name_ru": "г. Ош", "name_en": "Osh City", "center_lat": 40.5283, "center_lng": 72.7985, "zoom": 12, "sort_order": 2},
    {"id": "chuy", "country_code": "KG", "name_ky": "Чүй облусу", "name_ru": "Чуйская область", "name_en": "Chuy", "center_lat": 42.8333, "center_lng": 74.8333, "zoom": 9, "sort_order": 3},
    {"id": "talas", "country_code": "KG", "name_ky": "Талас облусу", "name_ru": "Таласская область", "name_en": "Talas", "center_lat": 42.5228, "center_lng": 72.2427, "zoom": 10, "sort_order": 4},
    {"id": "naryn", "country_code": "KG", "name_ky": "Нарын облусу", "name_ru": "Нарынская область", "name_en": "Naryn", "center_lat": 41.4287, "center_lng": 75.9911, "zoom": 9, "sort_order": 5},
    {"id": "issyk_kul", "country_code": "KG", "name_ky": "Ысык-Көл облусу", "name_ru": "Иссык-Кульская область", "name_en": "Issyk-Kul", "center_lat": 42.4907, "center_lng": 78.3936, "zoom": 9, "sort_order": 6},
    {"id": "osh_region", "country_code": "KG", "name_ky": "Ош облусу", "name_ru": "Ошская область", "name_en": "Osh Region", "center_lat": 40.1667, "center_lng": 73.1667, "zoom": 9, "sort_order": 7},
    {"id": "jalal_abad", "country_code": "KG", "name_ky": "Жалал-Абад облусу", "name_ru": "Джалал-Абадская область", "name_en": "Jalal-Abad", "center_lat": 40.9333, "center_lng": 73.0000, "zoom": 9, "sort_order": 8},
    {"id": "batken", "country_code": "KG", "name_ky": "Баткен облусу", "name_ru": "Баткенская область", "name_en": "Batken", "center_lat": 40.0626, "center_lng": 70.8194, "zoom": 9, "sort_order": 9},
]

KYRGYZSTAN_SOLUTIONS = [
    {
        "slug": "standard-non-slip-ramp",
        "category": "mobility",
        "venue_type": "buildings",
        "barrier_types": "missing_ramp,inaccessible_entrance",
        "effort_level": "medium",
        "title_ky": "Коопсуз жана тайгаланбаган пандус орнотуу",
        "title_ru": "Установка безопасного нескользящего пандуса",
        "title_en": "Installing a Safe Non-Slip Access Ramp",
        "summary_ky": "Коляскадагы адамдар, улгайган жарандар жана балдар арабасы менен кирүү үчүн стандарттуу жантайыңкылыгы бар (1:12) бекем пандус куруу.",
        "summary_ru": "Обустройство устойчивого пандуса с нормативным уклоном 1:12 для колясок, пожилых людей и родителей с детскими колясками.",
        "summary_en": "Build a stable 1:12 slope ramp with handrails so wheelchair users, older adults, and strollers can enter safely.",
        "steps_ky": [
            "Пандустун жантайыңкылыгын 1:12 (8% чейин) деңгээлинде сактаңыз — өтө тик рельс-пандустар кооптуу.",
            "Туурасы кеминде 100–120 см, эки тарабында 70 см жана 90 см бийиктикте кош кармагыч орнотуңуз.",
            "Үстүнө кышкысын муз тоңбогон тайгаланбас резина же рельефтүү бетон төшөңүз.",
            "Кире бериште бурулуу үчүн кеминде 150×150 см тегиз аянтча калтырыңыз.",
        ],
        "steps_ru": [
            "Соблюдайте уклон не круче 1:12 (до 8%) — узкие металлические рельсы опасны.",
            "Обеспечьте ширину не менее 100–120 см и двойные поручни с обеих сторон на высоте 70 и 90 см.",
            "Используйте морозостойкое нескользящее покрытие (рифлёный бетон или резиновую плитку).",
            "Предусмотрите разворотную площадку перед дверью не менее 150×150 см.",
        ],
        "steps_en": [
            "Keep the slope at 1:12 (up to 8%) or gentler; steep metal channel rails are unsafe.",
            "Provide at least 100–120 cm clear width with double-height handrails (70 cm and 90 cm) on both sides.",
            "Apply winter-ready non-slip surfacing such as textured concrete or rubber mats.",
            "Leave a flat 150×150 cm turning landing at the top and bottom of the ramp.",
        ],
        "local_context_ky": "Кыргызстандагы кышкы кар жана муз шарттарында жылмакай кафель өтө кооптуу. Чатырча (навес) орнотуу пандусту жыл бою коопсуз сактайт.",
        "local_context_ru": "В условиях зимних осадков в Кыргызстане гладкий кафель травмоопасен. Козырёк и нескользящее покрытие делают вход доступным круглый год.",
        "local_context_en": "In Kyrgyzstan's winter snow and ice, smooth ceramic tile becomes hazardous. Adding a canopy and non-slip surface keeps entrances usable year-round.",
        "standards_ref": "КР курулуш ченемдери (СНиП 35-01 / ISO 21542)",
    },
    {
        "slug": "accessible-building-entrance",
        "category": "mobility",
        "venue_type": "buildings",
        "barrier_types": "inaccessible_entrance",
        "effort_level": "low",
        "title_ky": "Босогосуз кире бериш жана ыңгайлуу эшиктер",
        "title_ru": "Безбарьерный вход и доступные дверные проёмы",
        "title_en": "Step-Free Entrances and Accessible Doors",
        "summary_ky": "Эски имараттардын кире беришиндеги бийик босоголорду алып салуу, эшик туткаларын алмаштыруу жана чакыруу баскычын орнотуу.",
        "summary_ru": "Устранение высоких порогов в действующих зданиях, установка удобных ручек и кнопки вызова помощи.",
        "summary_en": "Eliminate high door thresholds, widen clear openings, switch to lever handles, and add a reachable assistance bell.",
        "steps_ky": [
            "Эшиктин таза ачылуу туурасын кеминде 90 см кылыңыз; 2 см ашкан босоголорго чакан жантайыңкы өтмөк коюңуз.",
            "Айланма туткалардын ордуна бир кол менен оңой басыла турган рычаг туткаларды орнотуңуз.",
            "Убактылуу капиталдык пандус мүмкүн болбосо, 90–110 см бийиктикке чакыруу баскычын жана бүктөлмө пандус коюңуз.",
            "Айнек эшиктерге көз деңгээлинде ачык сары контраст белги чаптаңыз.",
        ],
        "steps_ru": [
            "Обеспечьте ширину дверного проёма не менее 90 см и сгладьте пороги выше 2 см мини-пандусами.",
            "Замените круглые ручки на нажимные рычажные.",
            "Разместите кнопку вызова персонала на высоте 90–110 см и переносной пандус при необходимости.",
            "Нанесите яркую контрастную маркировку на стеклянные двери.",
        ],
        "steps_en": [
            "Ensure at least 90 cm clear doorway width and bevel any threshold above 2 cm.",
            "Replace round knobs with lever-style door handles.",
            "Install a labeled staff call button at 90–110 cm height alongside a portable ramp where needed.",
            "Add high-contrast visual bands on glass doors at eye level.",
        ],
        "local_context_ky": "Кеңеш доорунда курулган мекемелерде жана дарыканаларда бийик босоголор көп кездешет. Резина өтмөктөр арзан жана тез орнотулат.",
        "local_context_ru": "Во многих старых зданиях, аптеках и офисах КР есть высокие пороги. Модульные резиновые съезды решают проблему быстро.",
        "local_context_en": "Many legacy buildings and pharmacies in Kyrgyzstan have high thresholds; modular rubber threshold ramps provide a fast upgrade.",
        "standards_ref": "ISO 21542 / КР МК 35-01",
    },
    {
        "slug": "reliable-elevator-access",
        "category": "mobility",
        "venue_type": "buildings",
        "barrier_types": "broken_elevator",
        "effort_level": "high",
        "title_ky": "Лифттердин үзгүлтүксүз иштеши жана 1-кабатта тейлөө",
        "title_ru": "Надёжная работа лифтов и обслуживание на 1-м этаже",
        "title_en": "Reliable Elevator Access and Ground-Floor Service Backup",
        "summary_ky": "Көп кабаттуу мекемелерде жана ооруканаларда лифттерди өз убагында оңдоо, Брайль баскычтарын орнотуу жана 1-кабатта тейлөө уюштуруу.",
        "summary_ru": "Техобслуживание лифтов, тактильные кнопки Брайля и организация приёма на первом этаже при ремонте.",
        "summary_en": "Maintain elevators proactively, add tactile/audio controls, and guarantee ground-floor service during repairs.",
        "steps_ky": [
            "Лифт бузулганда жарандарды 1-кабатта кабыл алуучу нөөмөт терезесин дайындаңыз.",
            "Лифттин баскычтарын 90–120 см бийиктикте Брайль белгилери жана үн кабарлагыч менен жабдыңыз.",
            "Лифтти оңдоо мөөнөтү тууралуу кире беришке ачык маалымат илиңиз.",
            "Кабинанын эшигинин ачылуу туурасын кеминде 80–90 см деңгээлинде камсыздаңыз.",
        ],
        "steps_ru": [
            "На время ремонта лифта организуйте приём посетителей на 1-м этаже.",
            "Разместите кнопки вызова на высоте 90–120 см со шрифтом Брайля и голосовым оповещением.",
            "Публикуйте график ремонта лифта у входа и на сайте.",
            "Обеспечьте ширину дверного проёма кабины не менее 80–90 см.",
        ],
        "steps_en": [
            "Designate an accessible ground-floor service counter whenever an elevator is under repair.",
            "Place elevator buttons at 90–120 cm height with Braille labels and audio floor announcements.",
            "Post clear repair timelines at the building entrance.",
            "Maintain cab doorway clear widths of at least 80–90 cm.",
        ],
        "local_context_ky": "Ооруканаларда, ЦОНдордо жана облустук мекемелерде 1-кабатта тейлөө терезесин ачуу оңдоо бүткүчө дароо жардам берет.",
        "local_context_ru": "В поликлиниках, ЦОНах и госучреждениях КР окно приёма на первом этаже снимает барьер немедленно.",
        "local_context_en": "In clinics and public offices across Kyrgyzstan, a ground-floor reception desk removes immediate barriers while repairs proceed.",
        "standards_ref": "ГОСТ Р 51631 / ISO 21542",
    },
    {
        "slug": "accessible-sidewalks-and-curbs",
        "category": "mobility",
        "venue_type": "transport",
        "barrier_types": "inaccessible_sidewalk,missing_ramp",
        "effort_level": "medium",
        "title_ky": "Тегиз тротуарлар жана жөө өтмөктөрдөгү бордюр түшүүлөрү",
        "title_ru": "Ровные тротуары и пониженные бордюры на переходах",
        "title_en": "Smooth Sidewalks and Flush Pedestrian Curb Cuts",
        "summary_ky": "Жөө жүргүнчүлөр жолун бийик бордюрлардан, ачык арыктардан жана тоскоолдуктардан тазалоо.",
        "summary_ru": "Устройство плавных съездов с тротуаров, безопасное перекрытие арыков и защита пешеходной зоны.",
        "summary_en": "Create flush curb ramps at crossings, safely cover irrigation channels (aryks), and keep pedestrian paths level.",
        "steps_ky": [
            "Ар бир жөө өтмөктө бордюрду жол деңгээлине чейин (1.5 см ашпагандай) жантайтып түшүрүңүз.",
            "Тротуарды кесип өткөн арыктардын үстүнө колясканын дөңгөлөгү тыгылбаган майда торлуу капкак орнотуңуз.",
            "Тротуардын кеминде 150 см бөлүгүн жарнама такталарынан жана унаалардан бош кармаңыз.",
            "Өтмөктүн алдына тактилдүү эскертүү плиткасын төшөңүз.",
        ],
        "steps_ru": [
            "Выполняйте понижение бордюра до уровня проезжей части (перепад не более 1,5 см).",
            "Закрывайте пересекающие тротуар арыки прочными решётками с мелкой ячейкой.",
            "Сохраняйте свободный проход шириной не менее 150 см.",
            "Укладывайте контрастную тактильную плитку перед переходом.",
        ],
        "steps_en": [
            "Install flush curb cuts (≤ 1.5 cm lip) at every pedestrian crossing.",
            "Cover sidewalk irrigation channels (aryks) with flush, narrow-slot grates.",
            "Keep at least 150 cm of sidewalk clear of parked cars and signage.",
            "Place tactile warning paving ahead of street crossings.",
        ],
        "local_context_ky": "Бишкек, Ош жана облус борборлорунда ачык арыктар жана бийик бордюрлар эң көп кездешкен тоскоолдук болуп саналат.",
        "local_context_ru": "Открытые арыки и высокие бордюры — частый барьер в городах КР, который легко устранить при ремонте улиц.",
        "local_context_en": "Open irrigation channels (aryks) and steep curbs are common across Kyrgyz cities and can be fixed during routine street works.",
        "standards_ref": "UNCRPD Art. 9 / КР жол стандарттары",
    },
    {
        "slug": "inclusive-public-transport-stops",
        "category": "mobility",
        "venue_type": "transport",
        "barrier_types": "inaccessible_sidewalk,inaccessible_entrance,missing_subtitles",
        "effort_level": "medium",
        "title_ky": "Жеткиликтүү коомдук транспорт жана аялдамалар",
        "title_ru": "Доступный общественный транспорт и остановки",
        "title_en": "Accessible Public Transport and Bus Stops",
        "summary_ky": "Автобус аялдамаларын коляскага ыңгайлаштыруу, айдоочуларды окутуу жана кыргыз-орус тилдеринде аялдамаларды үн/экран аркылуу жарыялоо.",
        "summary_ru": "Оборудование остановок, обучение водителей работе с аппарелью и дублирование остановок звуком и табло.",
        "summary_en": "Adapt bus stops for level boarding, train drivers on ramps, and provide bilingual Kyrgyz/Russian visual and audio stop announcements.",
        "steps_ky": [
            "Аялдамага кирүүчү жолду тегиздеп, коляска үчүн 150×150 см бош аянтча камсыздаңыз.",
            "Төмөн полдуу автобустардын айдоочуларын бүктөлмө пандусту ачып жардам берүүгө окутуңуз.",
            "Салондо кийинки аялдаманы кыргыз жана орус тилдеринде үн жана экран менен жарыялаңыз.",
            "Аялдаманын четине сары тактилдүү эскертүү сызыгын орнотуңуз.",
        ],
        "steps_ru": [
            "Выровняйте посадочную площадку остановки с местом 150×150 см для коляски.",
            "Проведите инструктаж водителей низкопольных автобусов по откидыванию аппарели.",
            "Дублируйте названия остановок голосом и на табло на кыргызском и русском языках.",
            "Обозначьте край площадки жёлтой тактильной полосой.",
        ],
        "steps_en": [
            "Ensure level boarding platforms with a 150×150 cm waiting space.",
            "Train low-floor bus drivers to pull close to curbs and deploy boarding ramps.",
            "Announce stops in Kyrgyz and Russian via audio and high-contrast visual boards.",
            "Mark platform edges with yellow tactile warning strips.",
        ],
        "local_context_ky": "Бишкек жана Ош шаарларында жаңы төмөн полдуу автобустар жүрүүдө; аялдамаларды тегиздөө алардын жеткиликтүүлүгүн толук ачат.",
        "local_context_ru": "В Бишкеке и Оше уже работают низкопольные автобусы — обустройство остановок и табло делает их полноценно доступными.",
        "local_context_en": "Modern low-floor buses operate in Bishkek and Osh; upgrading stop platforms unlocks full accessibility.",
        "standards_ref": "UNCRPD Art. 9 / ISO 21542",
    },
    {
        "slug": "braille-and-tactile-wayfinding",
        "category": "visual",
        "venue_type": "buildings",
        "barrier_types": "missing_braille",
        "effort_level": "low",
        "title_ky": "Брайль тактайчалары жана контрасттуу багыттоо белгилери",
        "title_ru": "Таблички со шрифтом Брайля и контрастная навигация",
        "title_en": "Braille Signage and High-Contrast Tactile Wayfinding",
        "summary_ky": "Көрүүсү начар жана азиз жарандар өз алдынча багыт алышы үчүн Брайль тактайчаларын жана сары контраст белгилерин орнотуу.",
        "summary_ru": "Установка табличек со шрифтом Брайля и контрастной жёлтой маркировки ступеней для незрячих и слабовидящих.",
        "summary_en": "Install tactile Braille room signs and high-contrast stair markings for blind and low-vision visitors.",
        "steps_ky": [
            "Эшиктин тутка тарабына 120–150 см бийиктикте кыргыз жана орус тилдериндеги Брайль тактайчаларын илиңиз.",
            "Тепкичтин биринчи жана акыркы баскычын ачык сары тайгаланбас сызык менен белгилеңиз.",
            "Жылтырабаган (матовый) фонго ири тамгаларды колдонуңуз.",
            "Кире бериштен маалымат терезесине чейин тактилдүү багыттоочу сызык төшөңүз.",
        ],
        "steps_ru": [
            "Разместите таблички со шрифтом Брайля на кыргызском и русском языках на высоте 120–150 см со стороны ручки.",
            "Выделите первую и последнюю ступени яркой жёлтой полосой.",
            "Используйте матовые вывески с крупным контрастным шрифтом.",
            "Проложите тактильную направляющую от входа к стойке приёма.",
        ],
        "steps_en": [
            "Mount raised-letter and Braille signs (in Kyrgyz and Russian) on the latch side of doors at 120–150 cm height.",
            "Mark the first and last steps of every staircase with bright yellow contrast strips.",
            "Use matte signage with large high-contrast sans-serif lettering.",
            "Add a tactile guide path from the main entrance to reception.",
        ],
        "local_context_ky": "Кыргыз Азиздер жана дүлөйлөр коомунун адистери менен кыргыз Брайль жазуусунун тактыгын текшерүү сунушталат.",
        "local_context_ru": "Рекомендуется проверять точность кыргызского и русского шрифта Брайля совместно с обществами незрячих КР.",
        "local_context_en": "Verify Kyrgyz and Russian Braille accuracy with local blind advocacy organizations in Kyrgyzstan.",
        "standards_ref": "ISO 17049 / ГОСТ Р 52875",
    },
    {
        "slug": "accessible-school-visual-materials",
        "category": "visual",
        "venue_type": "education",
        "barrier_types": "missing_braille,inaccessible_website",
        "effort_level": "low",
        "title_ky": "Мектеп жана ЖОЖдордо көрүүгө ыңгайлуу окуу чөйрөсү",
        "title_ru": "Визуально доступная учебная среда в школах и вузах",
        "title_en": "Visually Accessible Classrooms and Learning Materials",
        "summary_ky": "Көрүүсү начар окуучулар жана студенттер үчүн экран окугучка ылайык санарип китептерди жана ири шрифттүү материалдарды даярдоо.",
        "summary_ru": "Обеспечение крупношрифтовых материалов, текстовых PDF/DOCX для скринридеров и качественного освещения.",
        "summary_en": "Provide screen-reader-friendly textbooks, large-print handouts, and glare-free classroom lighting.",
        "steps_ky": [
            "Презентацияларда жана таркатмаларда кеминде 16–18 pt шрифт жана жогорку контраст колдонуңуз.",
            "Сүрөт-скан PDFтин ордуна текст таанылган DOCX, HTML же тексттик PDF файлдарын таратыңыз.",
            "Схемалар менен сүрөттөргө кыскача alt-текст түшүндүрмөсүн кошуңуз.",
            "Аудиториялардын номерлерин ири контрасттуу тактайчалар менен белгилеңиз.",
        ],
        "steps_ru": [
            "Используйте шрифт не менее 16–18 pt и высокий контраст в учебных материалах.",
            "Предоставляйте материалы в текстовом формате (DOCX, HTML, текстовый PDF), а не в виде фото-сканов.",
            "Добавляйте alt-текст к учебным графикам и схемам.",
            "Обеспечьте крупную контрастную нумерацию кабинетов.",
        ],
        "steps_en": [
            "Use at least 16–18 pt clean sans-serif fonts and strong contrast on slides and handouts.",
            "Share digital files as selectable text (DOCX, HTML, tagged PDF) rather than image scans.",
            "Add concise alt-text descriptions to charts and diagrams.",
            "Install large high-contrast room number signs.",
        ],
        "local_context_ky": "ЖОЖдордо скан-PDFтин ордуна тексттик документ колдонуу кошумча чыгымсыз эле экран окугуч колдонгон студенттерге жол ачат.",
        "local_context_ru": "Переход от скан-PDF к текстовым файлам в вузах КР не требует бюджета и сразу помогает студентам со скринридерами.",
        "local_context_en": "Replacing flat image scans with selectable text documents costs nothing and immediately supports screen-reader users.",
        "standards_ref": "WCAG 2.1 AA / PDF/UA",
    },
    {
        "slug": "kyrgyz-russian-video-subtitles",
        "category": "hearing",
        "venue_type": "digital",
        "barrier_types": "missing_subtitles",
        "effort_level": "low",
        "title_ky": "Видеолорго кыргызча жана орусча так субтитр кошуу",
        "title_ru": "Добавление субтитров на кыргызском и русском языках к видео",
        "title_en": "Adding Accurate Kyrgyz and Russian Video Subtitles",
        "summary_ky": "Расмий жарыялар, окуу видеолору жана маалыматтык роликтер үчүн синхрондолгон субтитрлерди жана жаңсоо тилин кошуу.",
        "summary_ru": "Создание точных синхронизированных субтитров и сурдоперевода для обучающих видео и объявлений.",
        "summary_en": "Provide synchronized closed captions in Kyrgyz and Russian—plus sign language for major public broadcasts.",
        "steps_ky": [
            "Ар бир окуу же расмий видеого текшерилген .SRT же .VTT субтитр файлын тиркеңиз.",
            "Субтитрлерди караңгы фондо ачык ак же сары тамга менен 2 саптан ашырбай көрсөтүңүз.",
            "Маанилүү үндөрдү ([коңгуроо], [эскертүү сигналы]) кашаа ичинде белгилеңиз.",
            "Маанилүү мамлекеттик кайрылууларга жаңсоо тилинин котормосун кошуңуз.",
        ],
        "steps_ru": [
            "Прикрепляйте вычитанные файлы субтитров (.SRT / .VTT) на кыргызском и русском языках.",
            "Отображайте текст на контрастной тёмной подложке не более 2 строк.",
            "Помечайте важные звуковые сигналы в скобках.",
            "Добавляйте сурдоперевод к важным государственным объявлениям.",
        ],
        "steps_en": [
            "Attach proofread .SRT or .VTT captions in Kyrgyz and Russian to educational and public videos.",
            "Render captions on a dark translucent backdrop, max 2 lines per frame.",
            "Include important non-speech audio cues in brackets.",
            "Provide sign language interpretation on major public broadcasts.",
        ],
        "local_context_ky": "Автоматтык кыргызча субтитрлер ката кетириши мүмкүн, андыктан текстти кыскача кол менен текшерип коюу сапатты кескин жогорулатат.",
        "local_context_ru": "Автораспознавание кыргызской речи пока ошибается, поэтому быстрая ручная вычитка субтитров очень важна.",
        "local_context_en": "Auto-captions often misrecognize Kyrgyz speech; quick manual proofreading makes videos genuinely accessible.",
        "standards_ref": "WCAG 2.1 SC 1.2.2 / 1.2.4",
    },
    {
        "slug": "hearing-friendly-classrooms-and-halls",
        "category": "hearing",
        "venue_type": "education",
        "barrier_types": "missing_subtitles,other",
        "effort_level": "medium",
        "title_ky": "Угуусу начар окуучулар жана жарандар үчүн визуалдык байланыш",
        "title_ru": "Доступная коммуникация в аудиториях и залах обслуживания",
        "title_en": "Hearing-Friendly Classrooms and Public Service Counters",
        "summary_ky": "Мектептерде, ЖОЖдордо жана ЦОНдордо визуалдык экрандарды, жакшы акустиканы жана текст аркылуу жазылууну киргизүү.",
        "summary_ru": "Визуальное дублирование очереди и объявлений, снижение эха и текстовые каналы записи.",
        "summary_en": "Combine visual announcement boards, reduced room echo, and text-based appointment channels.",
        "steps_ky": [
            "Бардык үн жарыяларын (кезек номери, коңгуроо, өрт сигналы) экран жана жарык индикатору менен кайталаңыз.",
            "Мугалимдин жүзүнө жарык туура түшүп, эрин кыймылынан окууга ыңгайлуу болушун камсыздаңыз.",
            "Телефон чалуудан тышкары онлайн форма же чат аркылуу кайрылуу мүмкүнчүлүгүн ачыңыз.",
            "Чоң залдарда жаңырыкты азайтуучу панелдерди же индукциялык илмекти колдонуңуз.",
        ],
        "steps_ru": [
            "Дублируйте голосовые вызовы и сигналы тревоги на экранах и световых маячках.",
            "Обеспечьте хорошее освещение лектора и выдавайте краткий конспект темы.",
            "Добавьте текстовую онлайн-запись наряду с телефонными номерами.",
            "Уменьшите эхо в больших залах и рассмотрите индукционную петлю.",
        ],
        "steps_en": [
            "Mirror voice announcements and alarms on visual screens and flashing indicators.",
            "Keep instructors well-lit for lip-reading and share written outlines.",
            "Provide text/web appointment booking alongside phone hotlines.",
            "Reduce echo in large halls and consider induction loops.",
        ],
        "local_context_ky": "Көп мекемелерде телефон гана көрсөтүлөт; жөнөкөй веб-форма же мессенджер кошуу угуусу начар жарандарга чоң жардам берет.",
        "local_context_ru": "Добавление веб-записи вместо записи только по телефону сразу устраняет барьер для глухих и слабослышащих.",
        "local_context_en": "Adding a simple text booking option alongside phone lines immediately removes a major barrier.",
        "standards_ref": "IEC 60118-4 / UNCRPD Art. 21",
    },
    {
        "slug": "quiet-sensory-spaces-education",
        "category": "sensory",
        "venue_type": "education",
        "barrier_types": "other",
        "effort_level": "low",
        "title_ky": "Мектептерде жана окуу жайларда тынч сенсордук бурч уюштуруу",
        "title_ru": "Организация тихой сенсорной зоны в школах и вузах",
        "title_en": "Creating Quiet Sensory Zones in Schools and Universities",
        "summary_ky": "Ашыкча ызы-чуудан жана жаркырак жарыктан чарчаган окуучулар үчүн тынч эс алуу бурчун жана түшүнүктүү навигация түзүү.",
        "summary_ru": "Спокойное пространство с мягким светом без мерцания и понятными пиктограммами.",
        "summary_en": "Set up a low-stimulation quiet corner with flicker-free lighting and clear pictorial schedules.",
        "steps_ky": [
            "Имараттын тынч бөлүгүндө жумшак отургучу бар чакан эс алуу бурчун бөлүңүз.",
            "Былпылдаган эски лампаларды көздү чарчатпаган туруктуу LED жарыкка алмаштырыңыз.",
            "Коридорлордо жөнөкөй сүрөттүү белгилерди (пиктограммаларды) колдонуңуз.",
            "Сабак тартибинин өзгөрүшүн алдын ала визуалдык тактада кабарлаңыз.",
        ],
        "steps_ru": [
            "Выделите тихий уголок вдали от шумных коридоров.",
            "Замените мерцающие лампы на спокойное LED-освещение.",
            "Используйте простые пиктограммы в школьной навигации.",
            "Предупреждайте об изменениях расписания заранее на визуальном стенде.",
        ],
        "steps_en": [
            "Designate a quiet corner away from high-traffic hallways.",
            "Replace flickering fluorescent tubes with calm flicker-free LEDs.",
            "Use clear pictorial icons for hallway wayfinding.",
            "Communicate schedule changes visually in advance.",
        ],
        "local_context_ky": "Мектеп китепканасынын бир бурчун тынч аймак катары жабдуу кошумча чоң каражат талап кылбайт.",
        "local_context_ru": "Тихую зону легко организовать на базе школьной библиотеки или ресурсного класса без крупных затрат.",
        "local_context_en": "A quiet corner inside a school library or resource room requires minimal budget and helps sensory-sensitive students thrive.",
        "standards_ref": "PAS 6463 (Design for the Mind)",
    },
    {
        "slug": "sensory-friendly-public-services",
        "category": "sensory",
        "venue_type": "buildings",
        "barrier_types": "other",
        "effort_level": "low",
        "title_ky": "Коомдук мекемелерде тынч жана түшүнүктүү тейлөө тартиби",
        "title_ru": "Спокойная и понятная среда в общественных учреждениях",
        "title_en": "Sensory-Friendly Public Service Spaces",
        "summary_ky": "Тейлөө залдарында ызы-чууну азайтуу, кадам-кадам көрсөтмөлөрдү илүү жана тынч күтүү ордун бөлүү.",
        "summary_ru": "Снижение шума, простые пошаговые инструкции с иконками и спокойные зоны ожидания.",
        "summary_en": "Lower background noise, display step-by-step visual guides, and provide calm waiting spaces.",
        "steps_ky": [
            "Күтүү залдарында катуу музыканы жана жаркылдаган жарнама экрандарын азайтыңыз.",
            "Кызмат алуу жолун 3–4 жөнөкөй кадам менен кыргызча-орусча тактага илиңиз.",
            "Кезекте көп күтпөө үчүн онлайн убакыт белгилөө мүмкүнчүлүгүн бериңиз.",
            "Күчтүү жасалма жыттарды жана көзгө тийген прожекторлорду колдонбоңуз.",
        ],
        "steps_ru": [
            "Убавьте громкую музыку и мигающие рекламные экраны в залах ожидания.",
            "Разместите простую визуальную инструкцию из 3–4 шагов на двух языках.",
            "Предлагайте предварительную онлайн-запись, чтобы сократить ожидание в толпе.",
            "Избегайте резких ароматизаторов и слепящего света.",
        ],
        "steps_en": [
            "Turn down loud music and flashing promotional screens in waiting halls.",
            "Post a 3-to-4-step bilingual visual guide explaining service flow.",
            "Offer online time-slot booking to avoid crowded waits.",
            "Avoid harsh artificial scents and glaring spotlights.",
        ],
        "local_context_ky": "Түшүнүктүү кадам-кадам көрсөтмөлөр сенсордук сезгич адамдарга да, улгайган жарандарга да жардам берет.",
        "local_context_ru": "Наглядные инструкции на двух языках удобны как людям с сенсорной чувствительностью, так и пожилым посетителям.",
        "local_context_en": "Clear bilingual step-by-step boards assist sensory-sensitive visitors and older adults alike.",
        "standards_ref": "PAS 6463 / Plain Language Guidelines",
    },
    {
        "slug": "wcag-accessible-digital-services",
        "category": "digital",
        "venue_type": "digital",
        "barrier_types": "inaccessible_website",
        "effort_level": "medium",
        "title_ky": "Веб-сайттарды жана тиркемелерди WCAG 2.1 стандартына ылайыктоо",
        "title_ru": "Приведение веб-сайтов и приложений к стандарту WCAG 2.1 AA",
        "title_en": "Making Websites and Apps WCAG 2.1 AA Accessible",
        "summary_ky": "Мамлекеттик порталдарды, банк жана окуу сайттарын клавиатура жана экран окугуч аркылуу толук жеткиликтүү кылуу.",
        "summary_ru": "Навигация с клавиатуры, контраст текста, метки для скринридеров и понятные формы на сайтах КР.",
        "summary_en": "Ensure full keyboard and screen-reader operability, strong contrast, Kyrgyz/Russian ARIA labels, and accessible forms.",
        "steps_ky": [
            "HTML тилин так белгилеңиз (`lang=\"ky\"`, `lang=\"ru\"`, `lang=\"en\"`) жана баш сөздөрдү (`h1–h3`) ирети менен түзүңүз.",
            "Бардык менюлар, баскычтар жана формалар чычкансыз (`Tab`, `Enter`, `Escape`) иштешин текшериңиз.",
            "Тексттин контрастын кеминде 4.5:1 кылып, 200% чоңойткондо текст кесилбешин камсыздаңыз.",
            "Ар бир киргизүү талаасына `<label>` байлап, каталарды түшүнүктүү текст менен жазыңыз.",
            "Сүрөттөргө мазмундуу `alt` жана иконка баскычтарга `aria-label` кошуңуз.",
        ],
        "steps_ru": [
            "Указывайте атрибут `lang` и правильную иерархию заголовков `h1–h3`.",
            "Проверьте управление всеми элементами только с клавиатуры с видимой рамкой фокуса.",
            "Соблюдайте контраст не ниже 4.5:1 и масштабирование до 200%.",
            "Свяжите поля форм с `<label>` и выводите понятные текстовые сообщения об ошибках.",
            "Заполните осмысленные `alt` у изображений и `aria-label` у кнопок-иконок.",
        ],
        "steps_en": [
            "Set accurate HTML `lang` attributes and logical `h1–h3` headings.",
            "Ensure all menus, modals, and forms work via keyboard with visible focus indicators.",
            "Maintain ≥ 4.5:1 contrast and clean reflow up to 200% zoom.",
            "Bind inputs to `<label>` tags and explain form errors in plain text.",
            "Add descriptive `alt` text and `aria-label` attributes.",
        ],
        "local_context_ky": "Кыргызстанда санарип мамлекеттик кызматтар жана мобилдик банкинг тез өсүүдө; WCAG талаптарын башынан киргизүү эң үнөмдүү жол.",
        "local_context_ru": "С быстрым ростом цифровых госуслуг и банкинга в КР внедрение WCAG 2.1 AA на старте обходится значительно дешевле переделок.",
        "local_context_en": "As digital public portals and mobile banking expand across Kyrgyzstan, baking WCAG 2.1 AA in early saves major retrofit costs.",
        "standards_ref": "W3C WCAG 2.1 Level AA",
    },
]


def seed_initial_data(db: Session) -> None:
    """Idempotently seed Kyrgyzstan country, 9 regions, and Solution Center entries."""
    if not db.get(Country, KYRGYZSTAN_COUNTRY["code"]):
        db.add(Country(**KYRGYZSTAN_COUNTRY))
        db.flush()

    for reg in KYRGYZSTAN_REGIONS:
        if not db.get(Region, reg["id"]):
            db.add(Region(**reg))

    for sol in KYRGYZSTAN_SOLUTIONS:
        exists = db.query(Solution).filter(Solution.slug == sol["slug"]).first()
        if not exists:
            db.add(
                Solution(
                    slug=sol["slug"],
                    country_code="KG",
                    category=sol["category"],
                    venue_type=sol["venue_type"],
                    barrier_types=sol["barrier_types"],
                    effort_level=sol["effort_level"],
                    title_ky=sol["title_ky"],
                    title_ru=sol["title_ru"],
                    title_en=sol["title_en"],
                    summary_ky=sol["summary_ky"],
                    summary_ru=sol["summary_ru"],
                    summary_en=sol["summary_en"],
                    steps_ky=json.dumps(sol["steps_ky"], ensure_ascii=False),
                    steps_ru=json.dumps(sol["steps_ru"], ensure_ascii=False),
                    steps_en=json.dumps(sol["steps_en"], ensure_ascii=False),
                    local_context_ky=sol["local_context_ky"],
                    local_context_ru=sol["local_context_ru"],
                    local_context_en=sol["local_context_en"],
                    standards_ref=sol["standards_ref"],
                )
            )
    db.commit()


def init_database() -> None:
    """Create all SQLite tables in database.db and seed Kyrgyzstan base records."""
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()


if __name__ == "__main__":
    init_database()
    print("Database initialized successfully at:", settings.DATABASE_URL)
