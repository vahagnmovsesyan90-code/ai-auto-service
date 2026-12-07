"""Ավտոսերվիսի մոդելները։ Տվյալները (գարաժներ, ծառայություններ, գներ) միայն բազայում են։"""
from dataclasses import dataclass, field
from datetime import time

# Շաբաթվա օրեր՝ 0 = Երկուշաբթի ... 6 = Կիրակի (ինչպես Python-ի weekday())
DAY_NAMES = ["Երկ", "Երք", "Չրք", "Հնգ", "Ուրբ", "Շբթ", "Կիր"]


@dataclass(frozen=True)
class Service:
    """Ծառայություն ընդհանուր կատալոգից (նույնն է բոլոր գարաժների համար)."""
    id: int
    name: str
    category: str
    keywords: tuple[str, ...] = ()  # բառեր, որոնցով վարորդը նկարագրում է խնդիրը
    sample_question: str = ""        # օրինակ հարց chat-ի «հաճախ հարցվող» chip-երի համար


@dataclass
class GarageService:
    """Կոնկրետ գարաժի գինը և տևողությունը կատալոգի ծառայության համար."""
    service_id: int
    price: int          # դրամ
    duration_min: int   # րոպե
    enabled: bool = True   # ադմինը կցում է ծառայությունը գարաժին, գարաժը միացնում/անջատում է. անջատվածը վարորդներին չի երևում


@dataclass
class Garage:
    id: int
    name: str
    address: str
    phone: str
    lat: float | None = None   # հաստատված կետ քարտեզի վրա (երթուղու համար)
    lng: float | None = None
    # օր -> (բացում, փակում); եթե օրը բացակայում է, գարաժը փակ է
    hours: dict[int, tuple[time, time]] = field(default_factory=dict)
    # service_id -> GarageService
    services: dict[int, GarageService] = field(default_factory=dict)
    active: bool = True        # False՝ անջատված է. վարորդները չեն տեսնում (chat, որոնում, ցանկ), տվյալները մնում են
