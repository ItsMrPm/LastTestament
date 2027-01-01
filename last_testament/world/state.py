"""Global + group world state, and the Europe–Japan war timeline.

War arc (from the design doc, section 6):
 0 dormant → 1 Nima deposes Genghis → 2 invasion via Poland →
 3 European rulers unite → 4 war begins, stalemate →
 5 neither side can win → 6 peace talks → 7 Nima proposes a
 nuclear-ban treaty.
The player is never forced to a side: europe | japan | peace | neutral
all remain live options and change the recorded outcome.
"""
from __future__ import annotations

from dataclasses import dataclass, field

WAR_STAGES = [
    ("dormant", "جهان Convergence تازه آرام شده؛ هیچ جنگی در کار نیست."),
    ("deposition", "نیما شیرپور چنگیز خان را از قدرت برکنار کرد؛ امپراطور تازه ژاپن تخت را آرام گرفت."),
    ("invasion", "نیما از مسیر لهستان به اروپا حمله کرد؛ جاده‌های لهستان زیر چکمه و تاریخ جدید رفتند."),
    ("europe_unites", "حاکمان اروپا متحد شدند تا جلوی ژاپن بایستند؛ از مسیِ اسپانیا تا خیامِ اتریش."),
    ("stalemate", "جنگ آغاز شد، اما هیچ‌کس پیروز قطعی نیست؛ هر نوبت، یک الگوی تکراری."),
    ("no_winner", "جنگ به نفع هیچ‌کس تمام نمی‌شود؛ فرسایشِ طرفین معلوم است."),
    ("peace_talks", "طرفین به صلح رسیدند؛ میز مذاکره جای میدان جنگ را گرفت."),
    ("treaty_proposed", "نیما شیرپور پیشنهاد امضای قرارداد ممنوعیت سلاح‌های هسته‌ای را مطرح کرد."),
]

FACTIONS = ("europe", "japan", "peace", "neutral")


@dataclass
class WorldState:
    war_stage: int = 0
    europe_score: int = 0
    japan_score: int = 0
    peace_score: int = 0
    neutral_score: int = 0
    flags: dict = field(default_factory=dict)
    ambient_rests: int = 0  # rests by any player can advance ambient history slightly

    @property
    def stage_name(self) -> str:
        return WAR_STAGES[max(0, min(self.war_stage, len(WAR_STAGES) - 1))][0]

    @property
    def stage_text(self) -> str:
        return WAR_STAGES[max(0, min(self.war_stage, len(WAR_STAGES) - 1))][1]

    def to_dict(self) -> dict:
        return {
            "war_stage": self.war_stage,
            "europe_score": self.europe_score,
            "japan_score": self.japan_score,
            "peace_score": self.peace_score,
            "neutral_score": self.neutral_score,
            "flags": dict(self.flags),
            "ambient_rests": self.ambient_rests,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "WorldState":
        return cls(
            war_stage=int(data.get("war_stage", 0)),
            europe_score=int(data.get("europe_score", 0)),
            japan_score=int(data.get("japan_score", 0)),
            peace_score=int(data.get("peace_score", 0)),
            neutral_score=int(data.get("neutral_score", 0)),
            flags=dict(data.get("flags", {})),
            ambient_rests=int(data.get("ambient_rests", 0)),
        )

    def advance_war(self, to_stage: int | None = None) -> tuple[int, str]:
        """Advance the war by one stage (or to an explicit stage)."""
        target = self.war_stage + 1 if to_stage is None else to_stage
        target = max(self.war_stage, min(target, len(WAR_STAGES) - 1))
        self.war_stage = target
        return target, self.stage_text

    def apply_faction_choice(self, choice: str) -> dict:
        if choice not in FACTIONS:
            raise ValueError(f"unknown faction choice {choice!r}")
        if choice == "europe":
            self.europe_score += 2
        elif choice == "japan":
            self.japan_score += 2
        elif choice == "peace":
            self.peace_score += 3
            if self.war_stage in (4, 5):
                self.advance_war(6)
        else:
            self.neutral_score += 1
        self.flags[f"faction_{choice}"] = self.flags.get(f"faction_{choice}", 0) + 1
        return self.to_dict()

    def war_outcome(self) -> str:
        """Recorded ending flavour once the treaty stage is reached."""
        scores = {
            "europe": self.europe_score,
            "japan": self.japan_score,
            "peace": self.peace_score,
            "neutral": self.neutral_score,
        }
        best = max(scores, key=scores.get)
        if self.war_stage < len(WAR_STAGES) - 1:
            return "ongoing"
        return {
            "europe": "قرارداد با مهر اروپا امضا شد؛ نیما پذیرفت، اما اروپا هزینه جنگ را پرداخت.",
            "japan": "قرارداد به پیشنهاد نیما امضا شد؛ اروپا مجبور شد پای میز بنشیند.",
            "peace": "میانجی‌گری بازیکنان صلح را ساخت؛ قرارداد ممنوعیت، پیروزی مشترک همه شد.",
            "neutral": "بازیکنان بی‌طرف ماندند و جهان خودش به صلح رسید؛ گاهی نایستادن هم یک انتخاب است.",
        }[best]

    def ambient_tick(self, every: int = 25) -> bool:
        """Some history happens without any given player.

        Every ``every`` bonfire rests across all players, the world
        creaks one stage forward (but never past the stalemate on its
        own — peace needs people).
        """
        self.ambient_rests += 1
        if self.ambient_rests % every == 0 and self.war_stage < 5:
            self.advance_war()
            return True
        return False
