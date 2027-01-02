# Walking Miner
# For Eldergate
# By: InstaCare/Leigheas/Dobby

# Mining now with enhanced QOL features!
# Features:
#       * Ability to auto-detect your blue beetles and fire beetle and adjust accordingly
#       * Can still manually set your beetle serials and amount of beetles if you wish to
#       * Automatically smelts
#       * Will move all resources to blue beetle (multiple beetles if used)
#       * Will cram the beetles full untill it hits the weight you set.
#       * Will mine as you walk into a node.
#       * Once your beetles are filled up, script will tell you and then stop.

# How To Setup:
# 1. If you are wanting your beetles to be auto-detected, make sure auto_detect_beetles = True.
#       if not make sure auto_detect_beetles = False.
# 2. If not using auto-detect beetles then you will need to set number_of_beetles_to_use to 
#       the amount of beetles you want to use.
#       Then you will need to set the serial for each beetle (BEETLE1_SERIAL, BEETLE2_SERIAL ect.)
#       (Razor Enhanced > Inspect Entity > target beetle > Serial
# 3. Now set the max weight you want crammed into your beetle(s) with max_beetle_weight
#       1500 is a good amount and is the default.
# 4. Set the serial to the shovel under SHOVEL in the serials section.
#       Razor Enhanced > Inspect Entity > target axe > Serial
# 5. ORE_TYPES and blue_beetle_body_id and fire_beetle_body_id should not need to be changed 
#       unless your shard is different.
# 6. under MINING_RESOURCES are the itemid for the items that will be transferred to your beetle(s).
#       there is a list of items and their id so if you want to remove any and add them 
#       back later you can.
#
# 7. If your shard randomly inflicts damage while you are gathering make sure to set watch_health
#       to true
from System.Collections.Generic import List
from System import Byte
import sys
import time

# ***************************************
# **** Settings (Can Change) Start ****
# ***************************************
debug_mode = False              # set to true if needing to see debug messages
auto_detect_beetles = True      # change to true to auto detect beetles
max_beetle_weight = 1500        # change to how full you want your beetle to be
max_weight = Player.MaxWeight
smelt_weight = max_weight - 70

prospected = False
use_fire_beetle = True          # do you want to use a fire beetle?
auto_smelt_ore = True           # auto smelt ore
blue_beetle_body_id = 0x0317    # blue beetle body id
fire_beetle_body_id = 0x00A9    # fire beetle body id

watch_health = True             # checks health before taking certain actions
use_magery_to_heal = True
use_chiv_to_heal = False

sturdy = False
tool_kits_to_keep = 2
shovels_to_keep = 4
delay_drag = 600 

# Resource types to move to beetle
# add/remove the itemid from MINING_RESOURCES to tell system what to move. 
# reference id included for easy of use:
# 0x1BF2	Ingots			0x3192	Dark Sapphire 
# 0x3193	Turquoise		0x3194	Perfect Emerald
# 0x3195	Ecru Citrine	0x3197	Fire Ruby
# 0x3198	Blue Diamond	0x0F28	Small Piece of Blackrock
# 0x26B8	Saltpeter		0x19B9	Large Ore Pile only used when auto-smelt is off
MINING_RESOURCES = [
    0x1BF2,                                     	# Ingots
    0x3193, 0x3197, 0x3194, 0x3195, 0x3198, 0x3192, # Special Gems
    0x0F28, 0x26B8,                             	# Blackrock, Saltpeter
    0x0F8A, 0x0F8C,                             	# Pig Iron, Sulfurous Ash
    0x19B9                                      	# Large Ore Pile only used when auto-smelt is off
]
SHOVEL = 0x0F39
TOOL_KIT = 0x1EB8
ORE_TYPES = [0x19B7, 0x19B8, 0x19B9, 0x19BA]
TINKERING_GUMP = 0x7b28e708

# ***************************************
# **** Tracking Settings & Counters ****
# ***************************************

# Category 1: Metals
ingots_tracked = {
    "Iron Ingot": 0,
    "Dull Copper": 0,
    "Shadow Iron": 0,
    "Copper Ingot": 0,
    "Bronze Ingot": 0,
    "Golden Ingot": 0,
    "Agapite Ingot": 0,
    "Verite Ingot": 0,
    "Valorite Ingot": 0
}

# Category 2: Gems and Special Items
misc_tracked = {
    "Turquoise": 0,
    "Ecru Citrine": 0,
    "Fire Ruby": 0,
    "Perfect Emerald": 0,
    "Blue Diamond": 0,
    "Dark Sapphire": 0,
    "Saltpeter": 0,
    "Blackrock": 0,
    "Pig Iron": 0,
    "Sulfurous Ash": 0
}

RESOURCE_MAP = {
    (0x1BF2, 0): "Iron Ingot",
    (0x1BF2, 0x0973): "Dull Copper",
    (0x1BF2, 0x0966): "Shadow Iron",
    (0x1BF2, 0x096D): "Copper Ingot",
    (0x1BF2, 0x0972): "Bronze Ingot",
    (0x1BF2, 0x08A5): "Golden Ingot",
    (0x1BF2, 0x0979): "Agapite Ingot",
    (0x1BF2, 0x089F): "Verite Ingot",
    (0x1BF2, 0x08AB): "Valorite Ingot",
    (0x3193, -1): "Turquoise",
    (0x3195, -1): "Ecru Citrine",
    (0x3197, -1): "Fire Ruby",
    (0x3194, -1): "Perfect Emerald",
    (0x3198, -1): "Blue Diamond",
    (0x3192, -1): "Dark Sapphire",
    (0x26B8, -1): "Saltpeter",
    (0x0F28, -1): "Blackrock",
    (0x0F8A, -1): "Pig Iron",
    (0x0F8C, -1): "Sulfurous Ash"
}

# ***********************************************
# ****  No Need to Change beyond this point  ****
# ***********************************************

all_beetles_full = False
start_time = time.time()
last_gump_update = 0
is_paused = False
paused_elapsed = 0.0
pause_started_at = None

def get_formatted_runtime():
    current_paused = paused_elapsed
    if is_paused and pause_started_at is not None:
        current_paused += (time.time() - pause_started_at)
        
    elapsed = max(0, int(time.time() - start_time - current_paused))
    hours = elapsed // 3600
    minutes = (elapsed % 3600) // 60
    seconds = elapsed % 60
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

def find_blue_beetles_with_serials():
    beetles = []
    fil = Mobiles.Filter()
    fil.Enabled = True
    fil.RangeMax = 4
    fil.Notorieties = List[Byte](bytes([1]))
    for mob in Mobiles.ApplyFilter(fil):
        if mob.Body == blue_beetle_body_id and mob.Notoriety in (1, 2):
            beetles.append(mob.Serial)
    return beetles

def find_fire_beetles_with_serials():
    beetles = []
    fil = Mobiles.Filter()
    fil.Enabled = True
    fil.RangeMax = 4
    fil.Notorieties = List[Byte](bytes([1]))
    for mob in Mobiles.ApplyFilter(fil):
        if mob.Body == fire_beetle_body_id and mob.Notoriety in (1, 2):
            beetles.append(mob.Serial)
    return beetles 

if auto_detect_beetles == False:
    number_of_beetles_to_use = 3
    FIRE_BEETLE_SERIAL = 0x00000000
    BEETLE1_SERIAL = 0x000787BF 
    BEETLE2_SERIAL = 0x0008FF98
    BEETLE3_SERIAL = 0x0008F967
    BEETLE4_SERIAL = 0x00000000
    BEETLE5_SERIAL = 0x00000000
    BEETLE_SERIALS = [BEETLE1_SERIAL, BEETLE2_SERIAL, BEETLE3_SERIAL, BEETLE4_SERIAL, BEETLE5_SERIAL]
    fire_beetle_info = [FIRE_BEETLE_SERIAL] if FIRE_BEETLE_SERIAL != 0 else []
else:
    BEETLE_SERIALS = find_blue_beetles_with_serials()
    number_of_beetles_to_use = len(BEETLE_SERIALS)
    fire_beetle_info = find_fire_beetles_with_serials()

def setup_beetles(BEETLE_SERIALS, number_of_beetles_to_use):
    #Scans thru beetles to pull their serials, names, and backpacks.
    for i in range(number_of_beetles_to_use):
        serial = BEETLE_SERIALS[i]
        beetle = Mobiles.FindBySerial(serial)
        if not beetle:
            Player.HeadMessage(2125, f'Beetle {i+1} not found!')
            raise Exception(f"Beetle {i+1} not found!")
            
        Mobiles.WaitForProps(beetle, 500)
        weight = Mobiles.GetPropValue(beetle, "Weight")
        
        prop_name = Mobiles.GetPropStringByIndex(beetle, 0)
        raw_name = prop_name if prop_name else beetle.Name
        name = raw_name.strip() if raw_name and raw_name.strip() else f"Beetle {i+1}"
        
        backpack = beetle.Backpack
        if not backpack:
            Player.HeadMessage(2125, f'{name} backpack not found!!')
            raise Exception(f"{name} backpack not found!")
            
        globals()[f'beetle{i+1}'] = beetle
        globals()[f'beetle{i+1}_name'] = name
        globals()[f'beetle{i+1}_weight'] = weight
        globals()[f'beetle{i+1}_backpack'] = backpack

def set_beetle_weight_globals(number_of_beetles_to_use):
    for i in range(number_of_beetles_to_use):
        serial = BEETLE_SERIALS[i]
        beetle = Mobiles.FindBySerial(serial)
        if beetle:
            Mobiles.WaitForProps(beetle, 200)
            globals()[f'beetle{i+1}_weight'] = Mobiles.GetPropValue(beetle, "Weight")

def get_next_non_full_beetle():
    for i in range(number_of_beetles_to_use):
        weight = globals().get(f'beetle{i+1}_weight', 0)
        backpack = globals().get(f'beetle{i+1}_backpack', None)
        if weight < max_beetle_weight and backpack:
            return i, weight, backpack
    return None

def heal_player():
    while Player.Hits != Player.HitsMax:
        if use_magery_to_heal:
            Spells.CastMagery("Greater Heal")
            Target.WaitForTarget(10000, False)
            Target.Self()
            Misc.Pause(3000)
        elif use_chiv_to_heal:
            Spells.CastChivalry("Cleanse Wound")
            Target.WaitForTarget(10000, False)
            Target.Self()
            Misc.Pause(2000)

def check_health():
    if Player.Hits < Player.HitsMax:
        heal_player()

def smelt_ore(ores_to_smelt):
    if not fire_beetle_info:
        Player.HeadMessage(2125, "Error: No Fire Beetle found to smelt ore!")
        return
        
    target_beetle_serial = fire_beetle_info[0]
    
    for ore in ores_to_smelt:
        # Skip single iron ore piles if your shard doesn't allow smelting them
        if ore.ItemID == 0x19B7 and ore.Amount == 1:
            continue
            
        if watch_health:
            check_health()
            
        Items.UseItem(ore)
        Target.WaitForTarget(1000)
        Target.TargetExecute(target_beetle_serial)
        Misc.Pause(200)

def draw_stats_gump():
    global last_gump_update
    last_gump_update = time.time()
    
    gd = Gumps.CreateGump(True, True, False)
    gd.gumpId = 998877             
    gd.serial = Player.Serial      
    
    # Auto-calculate height based on active rows + timer + pause button
    total_rows = (
        len(ingots_tracked) +
        len(misc_tracked) +
        max(1, number_of_beetles_to_use)
    )
    total_height = 200 + (total_rows * 20)
    
    Gumps.AddBackground(gd, 0, 0, 250, total_height, 9270)
    Gumps.AddHtml(gd, 20, 15, 210, 20, "<BASEFONT COLOR=#FFA500><CENTER><B>MINING DASHBOARD</B></CENTER></BASEFONT>", False, False)
    
    #timer
    runtime_str = get_formatted_runtime()
    timer_color = "#FFFF00" if is_paused else "#00FF00"
    status_suffix = " (PAUSED)" if is_paused else ""
    
    Gumps.AddHtml(gd, 20, 38, 100, 20, "<BASEFONT COLOR=#CCCCCC>Session Time:</BASEFONT>", False, False)
    Gumps.AddHtml(gd, 115, 38, 115, 20, f"<BASEFONT COLOR={timer_color}><RIGHT>{runtime_str}{status_suffix}</RIGHT></BASEFONT>", False, False)
    
    y_offset = 65
        
    #Ingots
    Gumps.AddHtml(gd, 20, y_offset, 210, 20, "<BASEFONT COLOR=#FFD700><B>[ INGOTS ]</B></BASEFONT>", False, False)
    y_offset += 20
    
    for resource, count in ingots_tracked.items():
        Gumps.AddHtml(gd, 20, y_offset, 140, 20, f"<BASEFONT COLOR=#FFFFFF>{resource}:</BASEFONT>", False, False)
        color = "#00FF00" if count > 0 else "#AAAAAA"
        Gumps.AddHtml(gd, 160, y_offset, 70, 20, f"<BASEFONT COLOR={color}><RIGHT>{count}</RIGHT></BASEFONT>", False, False)
        y_offset += 20
        
    y_offset += 5
    
    # Gems & Misc.
    Gumps.AddHtml(gd, 20, y_offset, 210, 20, "<BASEFONT COLOR=#00FFFF><B>[ GEMS & MISC ]</B></BASEFONT>", False, False)
    y_offset += 20
    
    for resource, count in misc_tracked.items():
        Gumps.AddHtml(gd, 20, y_offset, 140, 20, f"<BASEFONT COLOR=#FFFFFF>{resource}:</BASEFONT>", False, False)
        color = "#00FF00" if count > 0 else "#AAAAAA"
        Gumps.AddHtml(gd, 160, y_offset, 70, 20, f"<BASEFONT COLOR={color}><RIGHT>{count}</RIGHT></BASEFONT>", False, False)
        y_offset += 20
        
    y_offset += 5

    # Beetle Weights
    Gumps.AddHtml(gd, 20, y_offset, 210, 20, "<BASEFONT COLOR=#FFA500><B>[ BEETLE WEIGHTS ]</B></BASEFONT>", False, False)
    y_offset += 20

    if number_of_beetles_to_use == 0:
        Gumps.AddHtml(gd, 20, y_offset, 210, 20, "<BASEFONT COLOR=#FF4444>No beetles detected</BASEFONT>", False, False)
        y_offset += 20
    else:
        for i in range(number_of_beetles_to_use):
            b_name = globals().get(f'beetle{i+1}_name', f'Beetle {i+1}')
            b_weight = globals().get(f'beetle{i+1}_weight', 0)
            
            if b_weight >= max_beetle_weight:
                w_color = "#FF4444"
            elif b_weight >= (max_beetle_weight * 0.8):
                w_color = "#FFFF00"
            else:
                w_color = "#00FF00"

            Gumps.AddHtml(gd, 20, y_offset, 130, 20, f"<BASEFONT COLOR=#FFFFFF>{b_name}:</BASEFONT>", False, False)
            Gumps.AddHtml(gd, 150, y_offset, 80, 20, f"<BASEFONT COLOR={w_color}><RIGHT>{int(b_weight)}/{max_beetle_weight}</RIGHT></BASEFONT>", False, False)
            y_offset += 20

    # Pause Resume
    y_offset += 10
    btn_label = "RESUME" if is_paused else "PAUSE"
    btn_color = "#00FF00" if is_paused else "#FFA500"
    
    Gumps.AddButton(gd, 65, y_offset, 4005, 4007, 1, 1, 0)
    Gumps.AddHtml(gd, 100, y_offset + 2, 100, 20, f"<BASEFONT COLOR={btn_color}><B>{btn_label}</B></BASEFONT>", False, False)
        
    Gumps.SendGump(gd.gumpId, Player.Serial, 10, 100, gd.gumpDefinition, gd.gumpStrings)

def check_gump_buttons():
    global is_paused, paused_elapsed, pause_started_at
    gdata = Gumps.GetGumpData(998877)
    if gdata and gdata.buttonid == 1:
        gdata.buttonid = -1
        is_paused = not is_paused
        
        if is_paused:
            pause_started_at = time.time()
            Player.HeadMessage(53, "Mining PAUSED")
        else:
            if pause_started_at is not None:
                paused_elapsed += (time.time() - pause_started_at)
                pause_started_at = None
            Player.HeadMessage(68, "Mining RESUMED")
            
        draw_stats_gump()

def move_resources():
    global all_beetles_full
    all_beetles_full = False
    set_beetle_weight_globals(number_of_beetles_to_use)
    
    for resource_id in MINING_RESOURCES:
        resources = Items.FindAllByID(resource_id, -1, Player.Backpack.Serial, False)
        for res in resources:
            beetle_info = get_next_non_full_beetle()
            if beetle_info is None:
                all_beetles_full = True
                return
            
            beetle_index, _, beetle_backpack = beetle_info
            amount = res.Amount 
            
            current_beetle_weight = globals().get(f'beetle{beetle_index+1}_weight', 0)
            available_beetle_weight = max_beetle_weight - current_beetle_weight
            
            if debug_mode == True:
                Player.HeadMessage(2125, f"DEBUG avail beetle weight: {available_beetle_weight}")
                
            if amount is None or amount == 0:
                continue
            
            # Ingots are 0.1 stone; reagents (Pig Iron/Sulfurous Ash) are 0.1 stone; gems/ores are 1 stone.
            if res.ItemID in (0x1BF2, 0x0F8A, 0x0F8C):
                weight_per_item = 0.1
            else:
                weight_per_item = 1.0
                
            max_movable = int(available_beetle_weight // weight_per_item)
            
            if max_movable <= 0:
                Player.HeadMessage(2125, f"Not enough space in Beetle {beetle_index+1}, skipping!")
                continue
                
            move_amount = min(amount, max_movable)
            
            if res.ItemID == 0x1BF2:
                if res.Hue == 0:
                    # Regular Iron: Leave 50 behind for tools
                    amount_to_move = max(0, amount - 50)
                    final_move_amount = min(amount_to_move, max_movable)
                    if final_move_amount > 0:
                        ingots_tracked["Iron Ingot"] += final_move_amount
                        Items.Move(res, beetle_backpack.Serial, final_move_amount)
                        Misc.Pause(delay_drag)
                else:
                    matched_color = RESOURCE_MAP.get((res.ItemID, res.Hue))
                    if matched_color and matched_color in ingots_tracked:
                        ingots_tracked[matched_color] += move_amount
                    Items.Move(res, beetle_backpack.Serial, move_amount)
                    Misc.Pause(delay_drag)
            else:
                matched_name = RESOURCE_MAP.get((res.ItemID, res.Hue)) or RESOURCE_MAP.get((res.ItemID, -1))
                if matched_name and matched_name in misc_tracked:
                    misc_tracked[matched_name] += move_amount
                Items.Move(res, beetle_backpack.Serial, move_amount)
                Misc.Pause(delay_drag)
                
    set_beetle_weight_globals(number_of_beetles_to_use)
    draw_stats_gump()

setup_beetles(BEETLE_SERIALS, number_of_beetles_to_use)
set_beetle_weight_globals(number_of_beetles_to_use)

def get_tool_kits():
    return Items.FindAllByID(TOOL_KIT, 0, Player.Backpack.Serial, True)

def get_shovels():
    return Items.FindAllByID(SHOVEL, -1 if sturdy else 0, Player.Backpack.Serial, True)

def gump_check():
    if Gumps.CurrentGump() != TINKERING_GUMP:
        Items.UseItem(get_tool_kits()[0])
        Gumps.WaitForGump(TINKERING_GUMP, 2000)
        Gumps.SendAction(TINKERING_GUMP, 15)

def make_tool_kit():
    gump_check()
    Gumps.SendAction(TINKERING_GUMP, 23)
    Gumps.WaitForGump(TINKERING_GUMP, 2000)
    return True

def make_shovel():
    gump_check()
    Gumps.SendAction(TINKERING_GUMP, 72)
    Gumps.WaitForGump(TINKERING_GUMP, 2000)
    return True

def make_tools():
    kits = len(get_tool_kits())
    shovels = len(get_shovels())
    while kits < tool_kits_to_keep:
        if make_tool_kit():
            kits += 1
        Misc.Pause(200)
    while shovels < shovels_to_keep:
        if make_shovel():
            shovels += 1
        Misc.Pause(200)
    Gumps.CloseGump(TINKERING_GUMP)

# Draw the initial dashboard when the script boots up
draw_stats_gump()
number_of_hits = 0

# Main loop
while not Player.IsGhost:
    check_gump_buttons()
    
    if is_paused:
        if time.time() - last_gump_update >= 1.0:
            draw_stats_gump()
        Misc.Pause(200)
        continue

    if time.time() - last_gump_update >= 1.0:
        draw_stats_gump()

    try:
        tool = get_shovels()[0]
    except IndexError:
        Player.HeadMessage(2125, 'Out of tools, making more!!')
        make_tools()
        tool = get_shovels()[0]
      
    if not prospected:
        land = Statics.GetStaticsTileInfo(Player.Position.X, Player.Position.Y, Player.Map)
        if land:
            Items.UseItemByID(0x0FB4, 0)
            Target.WaitForTarget(2000)
            Target.TargetExecute(Player.Position.X, Player.Position.Y, Player.Position.Z, land[0].StaticID)
            prospected = True
                        
    if watch_health:
        check_health()
        
    Target.TargetResource(tool, 'ore')
    Misc.Pause(750)
    
    if Journal.Search('There is no metal here to mine'):
        x, y = Player.Position.X, Player.Position.Y
        Player.HeadMessage(1254, "No ore here!")
        prospected = False
        Journal.Clear()
        while Player.Position.X == x and Player.Position.Y == y:
            check_gump_buttons()
            if time.time() - last_gump_update >= 1.0:
                draw_stats_gump()
            Misc.Pause(100)
    else:
        number_of_hits += 1
        
    if Journal.Search('You have found a'):
        m = Journal.GetLineText('You have found a', False)
        Player.HeadMessage(1266, m)
        Journal.Clear()

    Journal.Clear()

    if Player.Weight >= smelt_weight:
        if auto_smelt_ore and use_fire_beetle:
            Player.HeadMessage(2125, 'Smelting...')
            ores = []
            for ore_id in ORE_TYPES:
                found_ores = Items.FindAllByID(ore_id, -1, Player.Backpack.Serial, False)
                ores.extend(found_ores)
            smelt_ore(ores)
            
        Player.HeadMessage(2125, 'Moving stuff to beetle')
        move_resources()
        Misc.Pause(600)

    if all_beetles_full == True:
        Player.HeadMessage(2125, 'All beetles full! Go unload and get back to it!')
        break
