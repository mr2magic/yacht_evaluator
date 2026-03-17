"""Seed script: imports checklist data from yacht evaluator.sql into the database.

Run via: task db:seed  (or: python -m app.seed)
"""

from sqlalchemy.orm import Session

from app.database import engine
from app.models.checklist import ChecklistGroup, ChecklistItem

# ── Group definitions ─────────────────────────────────────────────────────────
# Each group defines the item number range it owns (inclusive).
# Items falling in a range are assigned to that group.

GROUPS: list[tuple[int, str, str]] = [
    (1, "General Info", "Seller details, ownership history, cost, condition, and documentation"),
    (
        2,
        "Dimensions & Exterior",
        "Physical dimensions, fuel capacity, dinghy, davits, and deck hardware",
    ),
    (
        3,
        "Engines & Transmission",
        "Engine specs, performance, fuel system, filters, and maintenance access",
    ),
    (
        4,
        "Docking, Anchoring & Safety",
        "Docking ease, anchor systems, safety equipment, and emergency gear",
    ),
    (
        5,
        "Hull, Props & Thrusters",
        "Hull condition, bottom paint, thru-hulls, zincs, thrusters, and trim tabs",
    ),
    (6, "Bilge & Ventilation", "Bilge pumps, bilge condition, ventilation, and blowers"),
    (
        7,
        "Electrical — Generation & Charging",
        "Generator, inverter, battery charger, battery banks, and alternators",
    ),
    (
        8,
        "Electrical — Shore Power & Distribution",
        "Shore power connection, electrical panel, grounding, and metering",
    ),
    (9, "Fresh Water System", "Water capacity, tanks, pumps, watermaker, hot water, and washdown"),
    (
        10,
        "Heads & Sanitation",
        "Number of heads, holding tank, toilet type, shower, Y-valve, and discharge",
    ),
    (
        11,
        "Appliances & Entertainment",
        "Washer/dryer, TV, stereo, HVAC, ice maker, and cell/satellite equipment",
    ),
    (
        12,
        "Upper Helm / Flybridge",
        "GPS, depth finder, radar, engine gauges, VHF, autopilot, steering, and canvas",
    ),
    (
        13,
        "Lower Helm / Pilothouse",
        "Lower helm instruments, VHF, thruster controls, and watch berth",
    ),
    (14, "Aft Deck & Swim Platform", "Aft deck dining, covers, roof, swim platform, and ladder"),
    (
        15,
        "Salon & Interior",
        "Seating, tables, shelves, windows, lighting, and interior electronics",
    ),
    (16, "Galley", "Counter space, appliances, refrigeration, sink, and storage"),
    (17, "Guest Berth", "Bed size, closet, storage, privacy, port holes, and HVAC"),
    (18, "Master Suite", "Master stateroom bed, covers, port holes, and overhead hatch"),
]


# Maps item_number to group sort_order
def _assign_group(item_number: int) -> int:
    if item_number <= 200:
        return 1
    if item_number <= 305:
        return 2
    if item_number <= 505:
        return 3
    if item_number <= 725:
        return 4
    if item_number <= 810:
        return 5
    if item_number <= 905:
        return 6
    if item_number <= 985:
        return 7
    if item_number <= 1045:
        return 8
    if item_number <= 1130:
        return 9
    if item_number <= 1230:
        return 10
    if item_number <= 1320:
        return 11
    if item_number <= 1525:
        return 12
    if item_number <= 1570:
        return 13
    if item_number <= 1615:
        return 14
    if item_number <= 1725:
        return 15
    if item_number <= 1825:
        return 16
    if item_number <= 1910:
        return 17
    return 18  # Master Suite (1915–1935)


# ── Raw checklist data (from yacht evaluator.sql) ─────────────────────────────
# Section headers (items whose text matches the group name) are kept as items
# since they may be useful context. Items with placeholder text are skipped.

SKIP_ITEMS = {1305}  # item 1305 has text 'ITEM' — placeholder

RAW_ITEMS: list[tuple[int, str]] = [
    (90, "General"),
    (95, "Seller Location"),
    (100, "Warranty"),
    (105, "# Owners"),
    (110, "Manufacturer"),
    (115, "Salt Water vs Fresh Kept?"),
    (120, "Hours"),
    (125, "Age"),
    (130, "Cost"),
    (135, "Cost to bring up to Standard"),
    (140, "Room/ease for running wires"),
    (145, "Manuals"),
    (150, "Spare Parts"),
    (155, "Survey Results"),
    (160, "Place for Bikes"),
    (165, "Hardware quality Stainless/gauge"),
    (170, "Fit/Finish"),
    (175, "Office Space?"),
    (180, "A place to sun"),
    (185, "Interior"),
    (190, "What is not original?"),
    (195, "Dingy included?"),
    (200, "Security System?"),
    (205, "Size/Misc"),
    (210, "Length Overall"),
    (215, "Hull Length (Waterline)"),
    (220, "Beam"),
    (225, "Gross Tons"),
    (230, "Weight"),
    (235, "Draft"),
    (240, "Bridge Clearance"),
    (245, "Easy Bridge Clear Possible"),
    (250, "Ease to lower radar arch"),
    (255, "Height keel to radar"),
    (260, "Deadrise"),
    (265, "Dingy Access"),
    (270, "Davits"),
    (275, "Outboard Storage"),
    (280, "Burgee Pole"),
    (285, "Decals"),
    (290, "Place for Grill"),
    (295, "Fuel Capacity"),
    (300, "Mechanical Level Gauge"),
    (305, "Inspection Port"),
    (310, "Engines/Transmission"),
    (315, "Brand"),
    (320, "Cylinders"),
    (325, "Fuel"),
    (330, "Carburetion"),
    (335, "Parts Availability"),
    (340, "HP"),
    (345, "Engine RPM @ Speed"),
    (350, "Access to engines"),
    (355, "Block heater?"),
    (360, "Engine room heater?"),
    (365, "Cooling System"),
    (370, "Cooling Type"),
    (375, "Drives"),
    (380, "Access to Drives"),
    (385, "Packing"),
    (390, "Ease of filling/draining Transmission"),
    (395, "Synchronizers?"),
    (400, "Trawler Speed"),
    (405, "Cruising Speed"),
    (410, "Max Speed"),
    (415, "Trawler Speed Consumption"),
    (420, "Cruising Speed Consumption"),
    (425, "Fuel Filters (dual?)"),
    (430, "Cleaning/polishing (diesels)"),
    (435, "Fuel Filters Access"),
    (440, "Ease of filling fuel"),
    (445, "Fuel tanks"),
    (450, "Oil Filters Access"),
    (455, "Oil Filters"),
    (460, "Oil Changing System"),
    (465, "Water Pump Access"),
    (470, "Alternators"),
    (475, "Replaced Components"),
    (480, "Engine access"),
    (485, "Lighting"),
    (490, "Parts Storage"),
    (495, "Get Home Engine"),
    (500, "Engine Monitor"),
    (505, "Oil Warning Label"),
    (510, "Safety/Anchor/Docking"),
    (515, "Halon?"),
    (520, "Access to Bow"),
    (525, "Access to Pier"),
    (530, "Unboard from mid-ships?"),
    (535, "Docking Ease"),
    (540, "Ease for Locking"),
    (545, "Ease for Tying to Pier"),
    (550, "Cleats accessible boat/pier"),
    (555, "Cleat Locations"),
    (560, "Cleat strength/Size"),
    (565, "Fender/Etc Storage"),
    (570, "Ladders?"),
    (575, "Toe/tripping hazards (cleats)"),
    (580, "Fenders Provided"),
    (585, "Ease to enter Salon"),
    (590, "Windlass/Anchor Ease"),
    (595, "Freefalling Windlass"),
    (600, "Bow windlass controls"),
    (605, "Anchor/size"),
    (610, "Anchor Rode"),
    (615, "Bow storage"),
    (620, "Stern anchor?"),
    (625, "Head Knockers"),
    (630, "Rode Storage"),
    (635, "CO/smoke"),
    (640, "Fire Ext"),
    (645, "Flares"),
    (650, "Flare Gun"),
    (655, "Flags"),
    (660, "EPIRB"),
    (665, "Horn"),
    (670, "Secondary Sound Device"),
    (675, "Preservers"),
    (680, "Throw Ring/storage"),
    (685, "Grab Rails"),
    (690, "Stern docking controls?"),
    (695, "Radar Deflector"),
    (700, "Bilge Pump Alarm"),
    (705, "Bilge Pump Counters"),
    (710, "Spilled Fuel Alarm"),
    (715, "Warning Labels"),
    (720, "Children/Pet Safety?"),
    (725, "Hull/Props/Thrusters"),
    (730, "Color"),
    (735, "Bottom Paint"),
    (740, "Thru hull fittings"),
    (745, "Thru Hull Valves"),
    (750, "Access to valves"),
    (755, "Zincs"),
    (760, "Galvanic Isolator?"),
    (765, "Material"),
    (770, "Teak Outside"),
    (775, "Condition"),
    (780, "Bow Thruster"),
    (785, "Stern Thrusters"),
    (790, "Bow Thruster guards?"),
    (795, "Trim Tabs"),
    (800, "Access to Tab Pump"),
    (805, "Strainers"),
    (810, "Strainer Access"),
    (815, "Bilge Pumps"),
    (820, "Access to pumps"),
    (825, "Tool Storage"),
    (830, "Keel"),
    (835, "Access to logs"),
    (840, "Rub rail protection?"),
    (845, "Ease to use fenders"),
    (850, "Ventilation"),
    (855, "Blower Type"),
    (860, "Drains/Gutters"),
    (865, "Prop type"),
    (870, "Prop Size"),
    (875, "Prop Cutters"),
    (880, "Signs of corrosion"),
    (885, "Dry/Clean Bilge"),
    (890, "Ease to Clean Bilge"),
    (895, "Ozone generator in bilge"),
    (900, "Struts/Rudder"),
    (905, "Can engine pump bilge?"),
    (910, "Gen Set/Charging/Power"),
    (915, "Gen Size"),
    (920, "Gen Hours"),
    (925, "Gen Set Amp Meter"),
    (930, "Inverter/size"),
    (935, "Battery Charger"),
    (940, "Smart Charger"),
    (945, "Battery Isolator"),
    (950, "Battery Switches"),
    (955, "Battery Amp Meter"),
    (960, "Alternator amp meter"),
    (965, "Battery Types"),
    (970, "Engine Batteries"),
    (975, "House Battery"),
    (980, "Gen Set Battery"),
    (985, "Other"),
    (990, "Shore Power Amp Meter"),
    (995, "DC Amp Meter"),
    (1000, "GenSet AC Amp Meter"),
    (1005, "Shore Power"),
    (1010, "Elec Panel Power distributed?"),
    (1015, "Shore Power Cord Storage"),
    (1020, "Cord?"),
    (1025, "Splitters"),
    (1030, "Ease to connect"),
    (1035, "Grounding"),
    (1040, "All Components Grounded?"),
    (1045, "Reverse Polarity Light?"),
    (1050, "Fresh Water"),
    (1055, "Water Capacity gallons"),
    (1060, "Access for filling"),
    (1065, "Mechanical Water Level Gauge"),
    (1070, "Remote Water Level Gauge"),
    (1075, "Water Tank Inspection Port"),
    (1080, "Water Tank"),
    (1085, "Water Pump Capacity"),
    (1090, "Accumulator?"),
    (1095, "External Hose Hook-up"),
    (1100, "Water pressure meter"),
    (1105, "Water Press. Regulator"),
    (1110, "Water Maker?"),
    (1115, "Hot Water (engine/elec?)"),
    (1120, "Washdown"),
    (1125, "Access to plumbing/Thru-Hulls"),
    (1130, "Head"),
    (1135, "Number of Heads"),
    (1140, "Holding Tank gallons"),
    (1145, "Head System"),
    (1150, "Head gauge"),
    (1155, "Full size toilet?"),
    (1160, "Shower"),
    (1165, "Storage"),
    (1170, "Mirrors"),
    (1175, "Standing Room"),
    (1180, "Head Room"),
    (1185, "Shelf Space"),
    (1190, "Ease to pump-out"),
    (1195, "Dressing Table"),
    (1200, "Elec Outlet"),
    (1205, "Y-Valve"),
    (1210, "Lockable Discharge"),
    (1215, "Discharge Plaque"),
    (1220, "Macerator"),
    (1225, "Reverse flow?"),
    (1230, "Vent Filter?"),
    (1235, "Appliances"),
    (1240, "Washer/Dryer"),
    (1245, "TV"),
    (1250, "DVD/CD"),
    (1255, "VCR"),
    (1260, "TV Antenna"),
    (1265, "Satellite TV"),
    (1270, "HVAC Water Pump"),
    (1275, "HVAC"),
    (1280, "HVAC Controls"),
    (1285, "Access to HVAC"),
    (1290, "Engine Heating capable?"),
    (1295, "Phone/Cable"),
    (1300, "Hamper"),
    (1310, "Ice Maker"),
    (1315, "Wet Bar/Fridge/Etc"),
    (1320, "Cell Phone Antenna"),
    (1325, "Upper Helm/Flybridge"),
    (1330, "Ease to see from"),
    (1335, "GPS"),
    (1340, "Depth Finder"),
    (1345, "Heat bar in lazarette?"),
    (1350, "Forward Looking Depth Finder?"),
    (1355, "Wiper"),
    (1360, "Place for charts, etc"),
    (1365, "Radar"),
    (1370, "Engine gauges"),
    (1375, "Fuel Economy Meter"),
    (1380, "Engine Sync Meter"),
    (1385, "VHF"),
    (1390, "External VHF Speaker"),
    (1395, "CD/Stereo"),
    (1400, "Table"),
    (1405, "Upholstery"),
    (1410, "Floor"),
    (1415, "Area"),
    (1420, "Storage for Pencils, etc"),
    (1425, "Captain's Chair Capacity"),
    (1430, "Cup Holders"),
    (1435, "Bimini Top"),
    (1440, "Eisenglass"),
    (1445, "Storage Cover"),
    (1450, "Canvas"),
    (1455, "Canvas condition"),
    (1460, "Canvas Storage"),
    (1465, "Remote Spot Light"),
    (1470, "Windlass Control"),
    (1475, "Radio - Other?"),
    (1480, "Auto-pilot"),
    (1485, "Room to Add other Electronics"),
    (1490, "Compass"),
    (1495, "Elec. Outlet"),
    (1500, "Access to Instrument panel"),
    (1505, "Steering"),
    (1510, "Shifting/throttle"),
    (1515, "Gen Set Indicator?"),
    (1520, "Engine Hour Meter"),
    (1525, "12 volt outlet?"),
    (1530, "Lower Helm"),
    (1535, "See Upper for general items"),
    (1540, "VHF Radio"),
    (1545, "Captain's Chair Capacity"),
    (1550, "Room to Add Meters"),
    (1555, "Pilot house doors (both sides)?"),
    (1560, "Bow/Stern Thrusters"),
    (1565, "Remote spotlight"),
    (1570, "Separate watch seat/berth?"),
    (1575, "Aft Deck"),
    (1580, "Dining"),
    (1585, "Covers"),
    (1590, "Roof"),
    (1595, "Cup Holders"),
    (1600, "Stereo"),
    (1605, "Swim Platform Ladder"),
    (1610, "Swim Platform"),
    (1615, "Electric Outlet"),
    (1620, "Salon"),
    (1625, "Sofa (loungable?)"),
    (1630, "Sofa/Dinette bed capable?"),
    (1635, "Separate Dinette"),
    (1640, "Dinette"),
    (1645, "Bed"),
    (1650, "Coffee Table"),
    (1655, "Chairs (comfort)"),
    (1660, "Seating Area"),
    (1665, "Tables"),
    (1670, "Shelves"),
    (1675, "Window Treatments"),
    (1680, "Sunlight"),
    (1685, "Entrance Door"),
    (1690, "Screen Door?"),
    (1695, "Door Locks"),
    (1700, "Windscreen Cover"),
    (1705, "Window Opens"),
    (1710, "Book Shelf"),
    (1715, "Other electronics"),
    (1720, "TV visible from galley?"),
    (1725, "Elec. Outlets"),
    (1730, "Galley"),
    (1735, "Counter Space"),
    (1740, "Ease To Cook"),
    (1745, "Pantry Space"),
    (1750, "Dishware Space"),
    (1755, "Dishes storage"),
    (1760, "Sink"),
    (1765, "Microwave"),
    (1770, "Blender"),
    (1775, "Oven"),
    (1780, "Toaster"),
    (1785, "Stove Supply"),
    (1790, "Stove"),
    (1795, "Refrigerator/Freezer"),
    (1800, "Refrigerator Type"),
    (1805, "Coffee maker"),
    (1810, "Access to Appliances"),
    (1815, "Counters"),
    (1820, "Trash Bin"),
    (1825, "Vent"),
    (1830, "Guest Berth"),
    (1835, "Location"),
    (1840, "Walk Around Bed"),
    (1845, "Size"),
    (1850, "Type"),
    (1855, "Closet"),
    (1860, "Drawers"),
    (1865, "Dressing Room"),
    (1870, "Reading Lights"),
    (1875, "Table Space"),
    (1880, "Port Holes"),
    (1885, "Overhead Hatch"),
    (1890, "HVAC Vent"),
    (1895, "Special Bed Covers Req'd?"),
    (1900, "Guest Berth Privacy"),
    (1905, "Noise"),
    (1910, "Room for Storing Suitcases?"),
    (1915, "Master Suite"),
    (1920, "Mattress"),
    (1925, "Bed Covers Included?"),
    (1930, "Port Holes/Screens"),
    (1935, "Overhead Hatch/Screen"),
]


def seed(session: Session) -> None:
    """Insert checklist groups and items if they don't already exist."""
    existing = session.query(ChecklistGroup).count()
    if existing > 0:
        print("Checklist data already seeded — skipping.")
        return

    # Create groups
    group_map: dict[int, ChecklistGroup] = {}
    for sort_order, name, description in GROUPS:
        group = ChecklistGroup(name=name, sort_order=sort_order, description=description)
        session.add(group)
        session.flush()
        group_map[sort_order] = group

    # Create items
    inserted = 0
    for item_number, item_text in RAW_ITEMS:
        if item_number in SKIP_ITEMS:
            continue
        sort_order = _assign_group(item_number)
        group = group_map[sort_order]
        item = ChecklistItem(
            group_id=group.id,
            item_number=item_number,
            item_text=item_text,
            active=True,
        )
        session.add(item)
        inserted += 1

    session.commit()
    print(f"Seeded {len(GROUPS)} checklist groups and {inserted} checklist items.")


if __name__ == "__main__":
    with Session(engine) as session:
        seed(session)
