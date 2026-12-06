"""Թեստերի համար ժամանակավոր Postgres բազա։ Յուրաքանչյուր թեստ իր բազան է ստանում
(DATABASE_URL-ի սերվերի վրա), որը պրոցեսի ավարտին ջնջվում է։ Իրական բազային չի դիպչում։
Օգտագործում՝ թեստի ամենասկզբում, մինչև api/db-ի import-ը.
    os.environ["DATABASE_URL"] = testdb.create()
"""
import atexit
import os
import secrets
from datetime import time

import psycopg

from data import Garage, GarageService, Service

DEFAULT_URL = "postgresql://autoservice:autoservice@127.0.0.1:5433/autoservice"


def _split(url: str) -> tuple[str, str]:
    base, _, name = url.rpartition("/")
    name, _, query = name.partition("?")
    return base, query


def create(prefix: str = "autoservice_test", sample: bool = True) -> str:
    """Ստեղծում է բազա և վերադարձնում նրա URL-ը։ Ավարտին բազան ջնջվում է։
    sample=True՝ լցնում է թեստային գարաժներով (տե՛ս seed), False՝ բազան մնում է դատարկ։"""
    base_url = os.getenv("TEST_DATABASE_URL") or os.getenv("DATABASE_URL") or DEFAULT_URL
    base, query = _split(base_url)
    name = f"{prefix}_{os.getpid()}_{secrets.token_hex(3)}"
    admin = f"{base}/postgres" + (f"?{query}" if query else "")
    with psycopg.connect(admin, autocommit=True) as c:
        c.execute(f'CREATE DATABASE "{name}"')
    atexit.register(drop, admin, name)
    url = f"{base}/{name}" + (f"?{query}" if query else "")
    if sample:
        seed(url)
    return url


def seed(url: str) -> None:
    """Ստեղծում է աղյուսակները և լցնում թեստային գարաժները (թեստերը հենվում են դրանց վրա)։
    Հավելվածն ինքը ոչինչ չի լցնում. իրական տվյալները միայն բազայում են։"""
    if "db" not in __import__("sys").modules:
        os.environ["DATABASE_URL"] = url      # db-ն հասցեն կարդում է import-ի պահին
    import db
    with psycopg.connect(url) as conn:
        conn.execute(db.SCHEMA)
        db._migrate(conn)
        for s in SERVICES:
            conn.execute("INSERT INTO services(id,name,category,keywords,sample_question) VALUES (%s,%s,%s,%s,%s)",
                         (s.id, s.name, s.category, ",".join(s.keywords), s.sample_question))
        for g in GARAGES:
            conn.execute("INSERT INTO garages(id,name,address,phone) VALUES (%s,%s,%s,%s)", (g.id, g.name, g.address, g.phone))
            for day, (o, c) in g.hours.items():
                conn.execute("INSERT INTO working_hours VALUES (%s,%s,%s,%s)", (g.id, day, f"{o:%H:%M}", f"{c:%H:%M}"))
            for gs in g.services.values():
                conn.execute("INSERT INTO garage_services VALUES (%s,%s,%s,%s)", (g.id, gs.service_id, gs.price, gs.duration_min))
        db._fix_sequences(conn)


def drop(admin_url: str, name: str) -> None:
    try:
        import db
        db.close()
    except Exception:
        pass
    try:
        with psycopg.connect(admin_url, autocommit=True) as c:
            c.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
    except Exception as e:  # ջնջման ձախողումը թեստը չի տապալում
        print("ժամանակավոր բազան չջնջվեց:", e)


# ---- Թեստային տվյալներ (միայն թեստերի համար. հավելվածը սրանք չի օգտագործում) ----
def _week(open_t: time, close_t: time, days=range(7)):
    return {d: (open_t, close_t) for d in days}


SERVICES = [
    Service(1, "Յուղի և ֆիլտրի փոխարինում", "Սպասարկում",
            ("յուղ", "ֆիլտր", "սպասարկում"), "Յուղը փոխելու ժամանակն է"),
    Service(2, "Արգելակային կոլոդկաների փոխարինում", "Արգելակներ",
            ("արգելակ", "կոլոդկա", "ճռռոց", "ձայն"), "Արգելակելիս ճռռոց է լսվում"),
    Service(3, "Անվադողերի փոխարինում և հավասարակշռում", "Անվադողեր",
            ("անվադող", "դող", "անիվ", "ակ", "պագրիշկա", "pagrishka", "шина", "колесо", "резина", "թրթռ"),   # հոմանիշներ, նաև խոսակցական/ռուսերեն
            "Անիվները թրթռում են արագության վրա"),
    Service(4, "Համակարգչային ախտորոշում", "Էլեկտրոնիկա",
            ("check engine", "լամպ", "ախտորոշ", "սկաներ", "վառվ"), "Check engine լամպը վառվում է"),
    Service(5, "Կախոցի ստուգում", "Կախոց",
            ("կախոց", "թակոց", "ամորտիզատոր"), "Փոսերի վրա թակոց է լսվում"),
    Service(6, "Օդորակիչի լիցքավորում", "Կլիմա",
            ("օդորակիչ", "ֆրեոն", "չի սառեցնում"), "Օդորակիչը չի սառեցնում"),
]

GARAGES = [
    Garage(
        1, "AutoPro Երևան", "Արշակունյաց 12", "+374 10 000001",
        hours=_week(time(9), time(18), range(0, 6)),  # Երկ–Շբթ
        services={
            1: GarageService(1, 8000, 45),
            2: GarageService(2, 15000, 90),
            3: GarageService(3, 6000, 40),
            4: GarageService(4, 5000, 30),
        },
    ),
    Garage(
        2, "Garage Kentron", "Տերյան 40", "+374 10 000002",
        hours=_week(time(10), time(19), range(0, 5)),  # Երկ–Ուրբ
        services={
            1: GarageService(1, 7000, 45),
            2: GarageService(2, 18000, 100),
            4: GarageService(4, 4000, 30),
            5: GarageService(5, 12000, 60),
            6: GarageService(6, 10000, 60),
        },
    ),
    Garage(
        3, "Speed Service", "Բաղրամյան 88", "+374 10 000003",
        hours=_week(time(8), time(20)),  # ամեն օր
        services={
            1: GarageService(1, 9000, 40),
            2: GarageService(2, 14000, 80),
            3: GarageService(3, 5000, 35),
            5: GarageService(5, 11000, 60),
        },
    ),
]
