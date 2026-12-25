"""Complaint themes for 1-2 star reviews, in English, Tagalog and Taglish.

A review gets every theme whose pattern it matches. NONE = no specific reason is
given or no pattern matched, so the rules cannot tell those two apart.
The rules were NOT checked by hand: a labeling sample was drawn but never used.
"""
import re

NEG = (r"(?:can'?t|cant|cannot|can not|could ?n[o']?t|couldnt|unable to|won'?t|wont|not able to|did ?n[o']?t|didnt|"
       r"does ?n[o']?t|doesnt|never|hard to|difficult to|failed to|hirap(?: na)?(?: mag)?|ayaw|di|d|hindi|hnd|hndi|dko|diko|dka)")
GAP = r"(?:\W+\w+){0,4}?\W+"

PATTERNS = {
    "LOGIN": [
        r"\b(?:ma|na|naka|di|dma|d ?ma|nabu|mabu)?-?buks[ae]?n?\b|\b(?:nabubuksan|nabuksan|mabuksan|dma ?buksan)\b(?=.*\b(?:gcash|app|apps|account|maya|grab)\b)",
        r"\b(?:tagal|long|slow|times)\b(?:\W+\w+){0,4}?\W+(?:to |ma ?-?|mag ?-?)?(?:open|log ?-?in)\b|\bre-?log(?:in)?\b|\bswitch(?:ing)? (?:accounts?|devices?)\b",
        r"\btama\w*(?:\W+\w+){0,4}?\W+(?:password|m?pin)\b",
        rf"\b{NEG}{GAP}(?:open|access|log ?-?in|login|sign ?-?in|enter|get in|ma ?-?open|maopen|mabuksan|mabukas|buksan|mag ?-?open|maka ?-?log\w*|maka ?-?pasok|makapasok|ma ?-?access|bumukas|bumubukas|mag ?-?bukas)\b",
        r"\b(?:log ?-?in|login|sign ?-?in)\b(?:\W+\w+){0,5}?\W+(?:fail\w*|error|problem|issue|hard|difficult|unable|invalid|expired|wrong|hassle|can'?t|won'?t|ayaw|hirap|hindi)",
        r"\b(?:problem|issue|trouble|error|hirap|hard|difficult\w*)\b(?:\W+\w+){0,4}?\W+(?:log(?:ging)? ?-?in|login|mag ?-?log ?-?in|opening|access\w*)\b",
        r"\b(?:locked|logged|log|lock|kicked) (?:me )?out\b", r"\b(?:forgot|reset|change|wrong|incorrect|re-?enter\w*)(?:\W+\w+){0,3}?\W+(?:password|m?pin)\b",
        r"authentication (?:has )?fail\w*", r"(?:hirap|ayaw|di|hindi|hnd|bakit|bat)(?:\W+\w+){0,4}?\W+(?:ma)?-?(?:open|buksan|mabuksan|bukas|maopen|log ?-?in|maka ?log)",
        r"\b1119\b",
    ],
    "CRASH_BUG": [
        r"\b(?:black|white|blank) ?screen\w*|\b(?:no|poor|check your|unstable|lost) (?:internet )?connection\b|\bcan'?t connect\b|\bsignal\b",
        r"\b(?:takes?|taking) (?:so |too |very )?(?:long|forever)(?:\W+\w+){0,3}?\W+(?:load|open|respond)|\berro codes?\b|\btrouble responding\b|\bayaw g(?:u?m)ana\b|\bout of the app\b",
        r"\bcrash\w*", r"\b(?:lag|lags|laggy|lagging|nag ?-?lag\w*|naglalag|glitch\w*|bug|bugs|buggy|freez\w*|froze|hang|hangs|hanging|nag ?-?hang\w*)\b",
        r"\berrors?\b|\bnag ?-?e+error\w*", r"\b(?:slow|sluggish|mabagal|bagal|ang ?bagal|matagal mag ?-?load\w*|slowest|napakabagal)\b",
        r"something went wrong|try again later|please try again",
        r"\b(?:auto(?:matically)?|keeps?|always|suddenly|kusa\w*|bigla\w*|lagi\w*|nag ?-?auto)\W+(?:\w+\W+){0,3}?(?:clos\w*|exit\w*|shut\w*|stop\w*|nag ?-?c?lo?se\w*|nagsasara|sara|log\w* out)",
        r"\b(?:white|black|blank) screen\b", r"\bnot (?:working|responding|loading|functioning)\b|\b(?:doesn'?t|does not|won'?t|will not) (?:work|load|respond)\b",
        r"\b(?:stuck|loading (?:lang|forever|always)|puro loading|laging loading|always loading|keeps? (?:on )?loading|nagloloko|sira|system (?:is )?(?:down|error|failure))\b",
        r"\bmaintenance\b",
    ],
    "UPDATE_DEVICE": [
        r"\b(?:update|updates|updated|updating|i ?-?update|mag ?-?update|nag ?-?update|inupdate|upgrade)\b",
        r"\bdevice (?:is )?(?:not|isn'?t|no longer|un)\W*(?:secure|safe|support\w*|compatible)", r"\b(?:not|in)\W*compatible\b|\bcompatib\w*",
        r"\b(?:malware|developer (?:mode|option\w*)|rooted|root|usb debugging|accessibility|security threat|threat detected|unsecure\w*)\b",
        r"\b(?:download|install|re-?install|uninstall)\w*(?:\W+\w+){0,4}?\W+(?:again|fail\w*|can'?t|won'?t|error|ulit)|\b(?:can'?t|cannot|won'?t|unable to|ayaw)(?:\W+\w+){0,2}?\W+(?:ma)?-?(?:download|install)",
    ],
    "VERIFY": [
        r"\b(?:just registered|mag ?-?a?register|a register|aliveness|liveness|under review)\b",
        r"\b(?:verif(?:y|ied|ying|ication|ied|yng)|very?fied|verifi\w*|ma ?-?verify|mag ?-?verify|pa ?-?verif\w*|kyc)\b(?!\W+(?:code|codes|otp|pin)\b)",
        r"\b(?:selfie|facial|face ?(?:id|scan\w*|recog\w*|verif\w*|detect\w*|auth\w*))\b|\b(?:scan\w*|verif\w*)(?:\W+\w+){0,3}?\W+face\b",
        r"\b(?:valid|national|phil\w*|student|school) ?-?id\b|\bid (?:card|picture|photo)\b|\bpassport\b",
        r"\b(?:create|creating|make|making|register\w*|registration|sign(?:ing)? ?-?up|gumawa|mag ?-?register|open(?:ing)?)\W+(?:\w+\W+){0,3}?(?:an? |new |ng )(?:\w+\W+)?acc(?:ount|t)?\b|\b(?:can'?t|cannot|unable to|hard to|hirap|failed)(?:\W+\w+){0,3}?\W+(?:register|sign ?-?up)\b",
    ],
    "OTP_CODE": [
        r"\bauth\w* codes?\b|\bo\.t\.p\b|\bneeds? codes?\b",
        r"\botps?\b", r"\b(?:verification|authentication|sms|security|confirmation|4 ?-?digit|6 ?-?digit|six digit|four digit|the|my|any|no|send(?:ing)?|receiv\w*) codes?\b(?!\W*-?\d)",
        r"\bcodes?\b(?:\W+\w+){0,4}?\W+(?:sent|send|receiv\w*|arriv\w*|come|dumating|dumadating|na ?-?receive\w*)",
    ],
    "MISSING_MONEY": [
        r"\b(?:steal\w*|stole|stolen|thie(?:f|ves)|theft|rob\w*|nakaw\w*|ninakaw\w*|nanakaw\w*|magnanakaw|nananakaw|kawatan|hacked?|hacker\w*|scam\w*|fraud\w*|estafa|unauthori[sz]ed)\b",
        r"\b(?:money|pera|balance|funds?|cash|savings|laman)\b(?:\W+\w+){0,5}?\W+(?:gone|missing|lost|disappear\w*|vanish\w*|nawala|nawawala|nawalan|deducted|nabawas\w*|kinuha|binawas\w*|decreas\w*)\b",
        r"\b(?:lost|lose|losing|missing|nawala|nawawala|nawalan|nawalang|nawawalang|took|taking|take|kinuha|deduct\w*)\b(?:\W+\w+){0,4}?\W+(?:money|pera|balance|funds?|cash|savings|pesos?|php)\b",
        r"\b(?:auto|automatic\w*)\W*(?:deduct\w*|debit\w*)\b|\b(?:deducted|nabawas\w*|binawas\w*|nagbabawas|kaltas|kinaltas\w*)\b",
        r"\b(?:subscri\w*|charged?)\b(?:\W+\w+){0,5}?\W+(?:without|twice|double|again|cancel\w*|unsub\w*)|\bunsubscribe\b|\b(?:double|extra) charg\w*",
    ],
    "PAYMENT_FAIL": [
        r"\b(?:hasn'?t|has not|haven'?t|not|didn'?t|hindi pa|d|di)\b(?:\W+\w+){0,2}?\W+(?:reflect\w*|receiv\w*|natata?nggap|natanggap|na ?-?receive|dumadating|dumating|arriv\w*)\b(?=.*\b(?:money|pera|cash|transfer|savings|sent|payment|load)\b)",
        r"\b(?:transfer|savings|nag ?-?send|nag ?-?transfer|pa ?-?load|money)\b(?=.*\b(?:hasn'?t|didn'?t received?|hindi pa dum\w*|tagal ma ?-?receive|natata?nggap|natanggap|still not|reflected)\b)",
        r"\bna?-?rerej\w*|\bpayment method\b(?:\W+\w+){0,4}?\W+(?:unlinked|not|removed)|\b(?:won'?t|doesn'?t|not) accept\w*(?:\W+\w+){0,3}?\W+payment",
        rf"\b{NEG}{GAP}(?:send|transfer|cash ?-?in|cash ?-?out|withdraw|pay|deposit|receive (?:the |my |any )?(?:money|payment|cash)|buy load|mag ?-?send|makapag ?-?send|mag ?-?transfer|makapag ?-?transfer|maka ?-?bayad|magbayad|mag ?-?cash|makapag ?-?cash|mag ?-?load|maka ?-?withdraw|scan)\b",
        r"\b(?:transactions?|transfers?|payments?|cash ?-?in|cash ?-?out|withdraw\w*|load|bank transfer|instapay|qr|bills?)\b(?:\W+\w+){0,5}?\W+(?:fail\w*|error|pending|declin\w*|delay\w*|unsuccessful|problem|issue|reject\w*|not (?:received|credited|reflect\w*|go(?:ing)?|successful|work\w*|process\w*)|didn'?t|did not|hindi|wala|ayaw|invalid|unavailable)\b",
        r"\b(?:fail\w*|pending|declin\w*|delay\w*|unsuccessful|reject\w*)\b(?:\W+\w+){0,2}?\W+(?:transactions?|transfers?|payments?|cash ?-?in|card)\b",
        r"\b(?:not|didn'?t|hindi|di|hnd)\W+(?:\w+\W+){0,2}?(?:credited|reflect\w*|na ?-?credit|nag ?-?reflect|pumasok|pumapasok|dumating ang pera)\b",
        r"\bcard\b(?:\W+\w+){0,4}?\W+(?:declin\w*|not work\w*|didn'?t work|won'?t|reject\w*)\b",
    ],
    "RESTRICTED": [
        r"\b(?:restrict\w*|suspend\w*|suspension|banned|ban|block|blocked|blocking|deactivat\w*|account (?:is |was |got |has been )?disabled|frozen|nirestrict\w*|na ?-?restrict\w*|na ?-?block\w*|na ?-?suspend\w*|blacklist\w*)\b",
        r"\b(?:on|na|nka|naka|under|in)\W*hold\b|\b(?:hold|holding|held|hino-?hold|hinold|na ?-?hold)\b(?:\W+\w+){0,4}?\W+(?:account|money|funds?|pera|acct)\b|\b(?:account|money|funds?|pera)\b(?:\W+\w+){0,4}?\W+(?:hold|held|locked)\b",
        r"\block(?:ed|ing)?(?:\W+\w+){0,2}?\W+(?:my |the )?account\b|\bunusual activity\b",
    ],
    "SUPPORT": [
        r"\b(?:customer|costumer|custumer|client|tech\w*|live|chat|app|grab|maya|gcash|help) ?-?(?:service|support|care|agents?|rep\w*|assistance|desk|cent(?:er|re))\b",
        r"\b(?:cs|csr|gigi|chat ?-?bots?|bots?|hotline|help ?-?line|agents?|tickets?|support team|support|helpdesk)\b",
        r"\b(?:ai|automated|robot)\b(?:\W+\w+){0,3}?\W+(?:chat\w*|repl\w*|respon\w*|answer\w*|assist\w*|understand)\b|\b(?:talk|chat|speak|relying)\w*(?:\W+\w+){0,2}?\W+ai\b|\bjust ai\b",
        r"\b(?:no|not|never|zero|without|walang|wala)(?:\W+\w+){0,2}?\W+(?:repl\w*|respon\w*|help|helpful|assist\w*|sagot|sumasagot|tugon|resolution|action|aksyon)\b|\bhindi (?:sila )?(?:sumasagot|nagrereply|nag ?-?reply|tumutulong)\b",
        r"\b(?:services?|serbisyo) (?:is |was |are )?(?:so |very |really )?(?:bad|poor|worst|terrible|trash|horrible|useless|sucks?|not good)\b|\b(?:bad|poor|worst|terrible|horrible) services?\b",
    ],
    "FEES_PRICES": [
        r"\bgrab\w* (?:too )?(?:much )?charg\w*|\btoo much charge\w*|\bcharge do much\b|\bbad prices\b|\binterest (?:is |rate )?(?:so |too |very )?high\b|\bcharging rm\b",
        r"\b(?:fees?|service charge|(?:hidden|transfer|extra|additional|transaction|cancellation|high) charges?|surcharge\w*|convenience fee|singil|surge|overcharg\w*|overpric\w*|expensive|pricey|mahal|ang mahal|napakamahal|costly|markup|mahal na)\b",
        r"\b(?:pric(?:e|es|ing)|rates?|fares?|harga|tarif)\b(?:\W+\w+){0,4}?\W+(?:high\w*|expensive|increas\w*|too much|crazy|unfair|up|ridiculous|mahal|naik|double\w*)\b|\b(?:high|higher|crazy|unfair|ridiculous) (?:pric\w*|fares?|rates?|charg\w*)\b",
        r"\b2 ?% \w*|\b\d+ ?% (?:charge|fee)\b|\bmoney ?-?grab\w*\b",
    ],
    "PROMO_REWARDS": [
        r"\bnotif\w*|\bxp\b|\bexp\b(?!\W+so bad)",
        r"\b(?:vouchers?|promos?|promotions?|discounts?|cash ?-?backs?|rewards?|points|coupons?|raffle|bonus\w*|freebies?|referrals?|missions?|lounge|offers?|free delivery|grab ?unlimited|streak)\b",
        r"\b(?:ads?|advertis\w*|notifications?|spam\w*|pop ?-?ups?|marketing)\b",
    ],
    "LOAN_CREDIT": [
        r"\b(?:g ?-?loan|loans?|g ?-?credit|g ?-?gives|borrow|pay ?-?later|easy ?credit|credit limit|credit score|g ?-?score|utang|umutang|pautang|mangutang|lend\w*|due date|overdue|collections?|harass\w*|bukad)\b",
        r"\b(?:maya|my|personal) credit\b",
    ],
    "DRIVER_RIDER": [
        r"\b(?:drivers?|riders?)\b(?=.*\b(?:zero patience|suplado|how to behave|not friendly|unsafe)\b)",
        r"\b(?:rude|racist|unprofessional|arrogant|bastos|smok\w*|reckless|dangerous\w*|attitude|behavio\w*|abus\w*|threaten\w*|laugh\w*|extort\w*|dishonest|scam\w*|refus\w*|ask\w* (?:for )?(?:extra|more|cash)|sopir|supir)\b(?=.*\b(?:drivers?|riders?|drivernya|supir|sopir)\b)",
        r"\b(?:drivers?|riders?|drivernya|supir|sopir|tài xế)\b(?=.*\b(?:rude|racist|unprofessional|arrogant|bastos|smok\w*|reckless|dangerous\w*|attitude|behavio\w*|abus\w*|threaten\w*|laugh\w*|extort\w*|dishonest|scam\w*|refus\w*|cancel\w*|ask\w*|lazy|bad|worst|terrible|overcharg\w*|didn'?t|did not|never|wrong|jelek|buruk|seenaknya|gak jelas|kabastos|pangit)\b)",
    ],
    "ORDER_BOOKING": [
        r"\b(?:maps?|alamat|gps|nearest place)\b|\b(?:di)?batal\w*|\bpembatalan\b|\bhủy|\bgiao hàng|\bnunggu\w*|\bmenunggu\b|\bfull hour to book\b|\bdeliver from\b",
        r"\bpuro (?:kayo )?cancel\b|\blong waiting time\b",
        r"\b(?:orders?|ordered|ordering|deliver\w*|food|grab ?food|grab ?mart|merchant|restaurant|parcel|pesan\w*|pesanan|makanan)\b(?=.*\b(?:cancel\w*|late|delay\w*|wrong|missing|never|not|didn'?t|wait\w*|long|hours?|refund\w*|lama|salah|batal|cold|spill\w*|incomplete|tagal|wala|hindi|worst|bad|slow|can'?t|cannot)\b)",
        r"\b(?:cancel\w*|late|delay\w*|wrong|missing|never|not|didn'?t|wait\w*|refund\w*|lama|salah|batal|cold|incomplete|tagal|can'?t|cannot)\b(?=.*\b(?:orders?|ordered|deliver\w*|food|parcel|pesanan|makanan)\b)",
        r"\b(?:book|booked|booking\w*|ride|rides|trip|pick ?-?up|pickup|taxi|driver|drivers|mag ?-?book|makapag ?-?book)\b(?=.*\b(?:cancel\w*|late|wait\w*|long|hours?|min(?:ute)?s|find\w*|no one|never|no driver\w*|unable|can'?t|cannot|hard|difficult|lama|tagal|hirap|available|accept\w*)\b)",
        r"\b(?:no|nobody|walang|wala|find\w*|hard|hirap|wait\w*|cancel\w*|lama|susah)\b(?=.*\b(?:drivers?|riders?|book|booking|rides?|taxi)\b)",
        r"\b(?:wrong|inaccurate) (?:location|address|pin|map)\b|\b(?:maps?|gps|location) (?:is |are )?(?:wrong|inaccurate|not accurate)\b",
    ],
}
GRAB_ONLY = {"DRIVER_RIDER", "ORDER_BOOKING"}
WORDING = {code: re.compile("|".join(f"(?:{p})" for p in ps), re.S) for code, ps in PATTERNS.items()}


def find_themes(review, app):
    """All matching theme codes. The driver and order themes only apply to Grab."""
    text = str(review).lower().replace("\u2019", "'")
    return [code for code, rx in WORDING.items()
            if rx.search(text) and (code not in GRAB_ONLY or app.startswith("Grab"))]
