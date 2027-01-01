# Walking Lumberjack
# for Eldergate
# By: InstaCare/Leigheas/Dobby

# Lumberjacking now with enhanced QOL features!
# Features:
#       * Ability to auto-detect your blue beetles and adjust accordingly
#       * Can still manually set your beetle serials and amount of beetles if you wish to
#       * Automatically cuts logs into boards to help with weight.
#       * Will move all resources to blue beetle (multiple beetles if used)
#       * Will cram the beetles full untill it hits the weight you set.
#       * Will chop trees when you walk up to them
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
# 4. Set the serial to the axe under AXE_SERIAL in the serials section.
#       Razor Enhanced > Inspect Entity > target axe > Serial
# 5. wood_logs and blue_beetle_body_id should not need to be changed unless your shard is different.
# 6. under LJ_RESOURCES are the itemid for the items that will be transferred to your beetle(s).
#       there is a list of items and their id so if you want to remove any and add them 
#       back later you can.
#
# 7. If your shard randomly inflicts damage while you are gathering make sure to set watch_health
#       to true
from System.Collections.Generic import List
from System import Byte
import sys
import time

start_time = time.time()
last_gump_update = 0

is_paused = False
paused_elapsed = 0.0
pause_started_at = None

    
# ***************************************
# ****  Settings (Can Change) Start  ****
# ***************************************
debug_mode = False                              # set to true if needing to see debug messages
auto_detect_beetles = True                      # change to true to auto detect beetles
max_beetle_weight = 1500                        # change to how full you want your beetle to be

#set watch_health to true if your shard will randomly inflict damage while gathering
watch_health = False
use_magery_to_heal = True   #set to true to use magery (greater heal)
use_chiv_to_heal = False    #set to true to use chivalry to heal (close wounds)


max_weight = Player.MaxWeight
start_chopping_logs_weight = max_weight - 50    #adjust as needed
stop_chopping_trees_weight = max_weight - 10    #adjust as needed
delay_drag = 600                                #only adjust due to lag

# serials
# uncomment out the first AXE_SERIAL and then comment out 
# the second AXE_SERIAL  if you wish to not have to choose the axe everytime
#AXE_SERIAL = 0x40F9310B                         # Change to your axe serial
AXE_SERIAL = Target.PromptTarget('Select Your Axe/Hatchet You Wish To Use')


# ===== ItemID =====
wood_logs = 0x1BDD                              # change only if the ItemID for logs are different
blue_beetle_body_id = 0x0317                    # Change if needed

# Resource types to move to beetle
# add/remove the itemid from LJ_RESOURCES to tell system what to move. 
# reference id included for easy of use:
# boards            0x1BD7  switch            0x2F5F
# bark fragment     0x318F  parasitic plant   0x3190
# lumi fungi        0x3191  brilliant amber       0x3199
# crystal shard     0x5738
LJ_RESOURCES = [0x1BD7, 0x2F5F, 0x318F, 0x3190, 0x3191, 0x3199, 0x5738]

# *******************************************************
# *** Chop Settings: True = Boards, False = Keep Logs ***
# *******************************************************
# change these if you wanna keep the type of wood as a log
# useful for community collections
CHOP_WOOD_FILTERS = {
    "Regular": True,       # Plain wood
    "Oak": True,             # Oak
    "Ash": True,             # Ash
    "Yew": True,             # Yew
    "Heartwood": True,      # Heartwood
    "Bloodwood": True,      # Bloodwood
    "Frostwood": True,       # Frostwood
    "Heartwood": True,      # Heartwood 
    "Bloodwood": True,      # Bloodwood 
    "Frostwood": True,       # Frostwood 
}

# *************************************
# ****  Settings (Can Change) End  ****
# *************************************

# ***************************************
# **** Tracking Settings & Counters ****
# ***************************************

# Category 1: Standard and Common Woods
common_woods_tracked = {
    "Plain Board": 0,
    "Oak Board": 0,
    "Ash Board": 0,
    "Yew Board": 0
}

# Category 2: Rare and Exotic Woods
rare_woods_tracked = {
    "Heartwood Board": 0,
    "Bloodwood Board": 0,
    "Frostwood Board": 0
}

# Category 3: Special Items
special_items_tracked = {
    "Switch": 0,
    "Bark Fragment": 0,
    "Parasitic Plant": 0,
    "Luminescent Fungi": 0,
    "Brilliant Amber": 0,
    "Crystal Shard": 0
}

# Precise Mapping for Board & Special IDs
WOOD_RESOURCE_MAP = {
    # --- BOARDS (0x1BD7) ---
    (0x1BD7, 0): "Plain Board",
    (0x1BD7, 0x07da): "Oak Board",
    (0x1BD7, 0x04a7): "Ash Board",
    (0x1BD7, 0x04a8): "Yew Board",
    (0x1BD7, 0x04a9): "Heartwood Board",
    (0x1BD7, 0x04aa): "Bloodwood Board",
    (0x1BD7, 0x047f): "Frostwood Board",

    # Special Items Mapping
    (0x2F5F, -1): "Switch",
    (0x318F, -1): "Bark Fragment",
    (0x3190, -1): "Parasitic Plant",
    (0x3191, -1): "Luminescent Fungi",
    (0x3199, -1): "Brilliant Amber",
    (0x5738, -1): "Crystal Shard"
}


# ***********************************************
# ****  No Need to Change beyond this point  ****
# ***********************************************

# stupid me forgot this which was causing a NameError on running
# from a fresh download
all_beetles_full = False 

# find nearby blue beetles and pull in their serial and name.
# will now find guild/friendly beetles as well ty chipjack(Sage/Erith/Echo) in discord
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
    
if auto_detect_beetles == False: # manual adding
    #change this to the total number of blue beetles you want to use (MAX IS 5)
    number_of_beetles_to_use = 3

    BEETLE1_SERIAL = 0x000787BF   # Change to your beetle serial
    BEETLE2_SERIAL = 0x0008FF98
    BEETLE3_SERIAL = 0x0008F967
    BEETLE4_SERIAL = 0x00000000
    BEETLE5_SERIAL = 0x00000000
    
    BEETLE_SERIALS = [BEETLE1_SERIAL, BEETLE2_SERIAL, BEETLE3_SERIAL, BEETLE4_SERIAL, BEETLE5_SERIAL]   
else: # auto detect beetles
    beetle_info = find_blue_beetles_with_serials()
    BEETLE_SERIALS = beetle_info
    number_of_beetles_to_use = len(BEETLE_SERIALS)

def setup_beetles(BEETLE_SERIALS, number_of_beetles_to_use):
    """
    Scans thru beetles to pull their serials, names, and backpacks for use 
    thru the script
    """
    for i in range(number_of_beetles_to_use):
        serial = BEETLE_SERIALS[i]
        beetle = Mobiles.FindBySerial(serial)
        if not beetle:
            Player.HeadMessage(2125, f'Beetle {i+1} not found! Check BEETLE_SERIALS[{i}] value.')
            raise Exception(f"Beetle {i+1} not found!")

        Mobiles.WaitForProps(beetle, 200)
        weight = Mobiles.GetPropValue(beetle, "Weight")
        name = beetle.Name.strip() if beetle.Name else f"Beetle {i+1}"
        
        if debug_mode == True:
            print(f"{name} weight: {weight}")

        backpack = beetle.Backpack
        if not backpack:
            Player.HeadMessage(2125, f'{name} backpack not found!!')
            raise Exception(f"{name} backpack not found!")

        # Dynamically assign variables in the global namespace
        globals()[f'beetle{i+1}'] = beetle
        globals()[f'beetle{i+1}_name'] = name
        globals()[f'beetle{i+1}_weight'] = weight
        globals()[f'beetle{i+1}_backpack'] = backpack

def set_beetle_weight_globals(number_of_beetles_to_use):
    if auto_detect_beetles == False:
        if number_of_beetles_to_use >= 1:
            beetle1 = Mobiles.FindBySerial(BEETLE1_SERIAL)
            Mobiles.WaitForProps(beetle1, 200)
            globals()['beetle1_weight'] = Mobiles.GetPropValue(beetle1, "Weight")
        if number_of_beetles_to_use >= 2:
            beetle2 = Mobiles.FindBySerial(BEETLE2_SERIAL)
            Mobiles.WaitForProps(beetle2, 200)
            globals()['beetle2_weight'] = Mobiles.GetPropValue(beetle2, "Weight")
        if number_of_beetles_to_use >= 3:
            beetle3 = Mobiles.FindBySerial(BEETLE3_SERIAL)
            Mobiles.WaitForProps(beetle3, 200)
            globals()['beetle3_weight'] = Mobiles.GetPropValue(beetle3, "Weight")
        if number_of_beetles_to_use >= 4:
            beetle4 = Mobiles.FindBySerial(BEETLE4_SERIAL)
            Mobiles.WaitForProps(beetle4, 200)
            globals()['beetle4_weight'] = Mobiles.GetPropValue(beetle4, "Weight")
        if number_of_beetles_to_use >= 5:
            beetle5 = Mobiles.FindBySerial(BEETLE5_SERIAL)
            Mobiles.WaitForProps(beetle5, 200)
            globals()['beetle5_weight'] = Mobiles.GetPropValue(beetle5, "Weight")
    else:
        for i in range(number_of_beetles_to_use):
            serial = BEETLE_SERIALS[i]
            beetle = Mobiles.FindBySerial(serial)
            Mobiles.WaitForProps(beetle, 200)
            globals()[f'beetle{i+1}_weight'] = Mobiles.GetPropValue(beetle, "Weight")

def heal_player():
    while Player.Hits != Player.HitsMax:
        if use_magery_to_heal:
            Spells.CastMagery("Greater Heal")
            Target.WaitForTarget(10000, False)
            Target.Self()
            Misc.Pause(3000)
        elif use_chiv_to_heal:
            Spells.CastChivalry("Cleanse Wound")
            Target.WaitForTarget(10000,False)
            Target.Self()
            Misc.Pause(2000)
        else:
            Player.HeadMessage(2125, "Somehow script got into heal_player with no method set!!!")
            Player.HeadMessage(2125, "Please report!!!!")
            Misc.ScriptStop('walking_lumberjack.py')
            
            
            
def check_health():
    if debug_mode == True:
        Player.HeadMessage(2125, "entered check health")
    if Player.Hits >= Player.HitsMax:
        if debug_mode == True:
            Player.HeadMessage(2125, "health full!")
        return
    else:
        heal_player()

def should_chop_this_log(log_item):
    """Checks the item ID and Hue against the configuration filter to decide if it should be chopped."""
    wood_name = WOOD_RESOURCE_MAP.get((log_item.ItemID, log_item.Hue)) or WOOD_RESOURCE_MAP.get((log_item.ItemID, -1))
    
    # Clean up the string to match your CHOP_WOOD_FILTERS dictionary keys
    if wood_name:
        clean_name = wood_name.replace(" Log", "").replace(" Plain", "Log/Board")
        if clean_name in CHOP_WOOD_FILTERS:
            return CHOP_WOOD_FILTERS[clean_name]
            
    return True 

def process_backpack_logs():
    """Loops through backpack logs and chops all of them into boards."""
    all_logs = Items.FindAllByID(wood_logs, -1, Player.Backpack.Serial, False)
    
    for log_pile in all_logs:
        if watch_health:
            check_health()
            
        Items.UseItem(AXE_SERIAL)
        Target.WaitForTarget(1500)
        Target.TargetExecute(log_pile)
        Misc.Pause(600)

#def chop_logs():
#    log = Items.FindByID(wood_logs, -1, Player.Backpack.Serial)
#    while log is not None:
#        if watch_health:
#            check_health()
#            Items.UseItem(axe_serial)
#            Target.WaitForTarget(5000, False)
#            Target.TargetExecute(log)
#            Misc.Pause(2000)
#            log = Items.FindByID(wood_logs, -1, Player.Backpack.Serial)
#        else:
#            Items.UseItem(axe_serial)
#            Target.WaitForTarget(5000, False)
#            Target.TargetExecute(log)
#            Misc.Pause(2000)
#            log = Items.FindByID(wood_logs, -1, Player.Backpack.Serial)
            

def get_next_non_full_beetle():
    # Returns the index and serial of the next beetle that isnt full.
    # Returns None if all beetles are full
    for i in range(number_of_beetles_to_use):
        weight = globals().get(f'beetle{i+1}_weight', None)
        serial = BEETLE_SERIALS[i]
        backpack = globals().get(f'beetle{i+1}_backpack', None)
        if weight is not None and backpack is not None and weight < max_beetle_weight:
            return i, serial, backpack
        else:
            current_beetle = str(i)
            #Player.HeadMessage(2125, f'Beetle {i} is full, going to next beetle!!')
    return None

def move_resources():
    global all_beetles_full
    all_beetles_full = False
    set_beetle_weight_globals(number_of_beetles_to_use)
    
    for resource_id in LJ_RESOURCES:
        resources = Items.FindAllByID(resource_id, -1, Player.Backpack.Serial, False)
        for res in resources:
            beetle_info = get_next_non_full_beetle()
            if beetle_info is None:
                all_beetles_full = True
                return
            
            beetle_index, _, beetle_backpack = beetle_info
            
            amount = res.Amount 
            if amount is None or amount == 0:
                continue
            
            current_beetle_weight = globals().get(f'beetle{beetle_index+1}_weight', 0)
            available_beetle_weight = max_beetle_weight - current_beetle_weight
            
            # --- DYNAMIC WEIGHT CALCULATION ---
            weight_per_item = 2.0 if res.ItemID == 0x1BDD else 1.0
            max_movable = int(available_beetle_weight // weight_per_item)
            
            if max_movable <= 0:
                Player.HeadMessage(2125, f"Not enough space in Beetle {beetle_index+1}, skipping!")
                continue
                
            move_amount = min(amount, max_movable)
            
            # --- DATA DICTIONARY TRACKING ---
            matched_resource = WOOD_RESOURCE_MAP.get((res.ItemID, res.Hue)) or WOOD_RESOURCE_MAP.get((res.ItemID, -1))
            
            if matched_resource:
                if matched_resource in common_woods_tracked:
                    common_woods_tracked[matched_resource] += move_amount
                elif matched_resource in rare_woods_tracked:
                    rare_woods_tracked[matched_resource] += move_amount
                elif matched_resource in special_items_tracked:
                    special_items_tracked[matched_resource] += move_amount
            else:
                fallback_name = f"Unknown (ID: {hex(res.ItemID)})"
                if fallback_name not in common_woods_tracked:
                    common_woods_tracked[fallback_name] = 0
                common_woods_tracked[fallback_name] += move_amount

            if debug_mode == True:
                Player.HeadMessage(2125, f"DEBUG move amount: {move_amount}")
                
            Items.Move(res, beetle_backpack.Serial, move_amount)
            Misc.Pause(delay_drag)
            
            # Update beetle weights FIRST so the gump displays the new weight
            set_beetle_weight_globals(number_of_beetles_to_use)
            draw_lumber_gump()
            

# Initialize Beetle information
setup_beetles(BEETLE_SERIALS, number_of_beetles_to_use) # pull in serials and backpack info
set_beetle_weight_globals(number_of_beetles_to_use) # pull in initial weights

def get_formatted_runtime():
    current_paused = paused_elapsed
    if is_paused and pause_started_at is not None:
        current_paused += (time.time() - pause_started_at)
        
    elapsed = max(0, int(time.time() - start_time - current_paused))
    hours = elapsed // 3600
    minutes = (elapsed % 3600) // 60
    seconds = elapsed % 60
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    
def draw_lumber_gump():
    """Generates a clean, auto-sized movable dashboard tracking layout."""
    global last_gump_update
    last_gump_update = time.time()
    
    gd = Gumps.CreateGump(True, True, False)
    gd.gumpId = 887766             
    gd.serial = Player.Serial      
    
    # Auto-calculate height (+35px added for Pause/Resume button at bottom)
    total_rows = (
        len(common_woods_tracked) +
        len(rare_woods_tracked) +
        len(special_items_tracked) +
        max(1, number_of_beetles_to_use)
    )
    total_height = 220 + (total_rows * 20)
    
    Gumps.AddBackground(gd, 0, 0, 250, total_height, 9270)
    Gumps.AddHtml(gd, 20, 15, 210, 20, "<BASEFONT COLOR=#FFA500><CENTER><B>LUMBER DASHBOARD</B></CENTER></BASEFONT>", False, False)
    
    # --- SESSION TIMER ---
    runtime_str = get_formatted_runtime()
    timer_color = "#FFFF00" if is_paused else "#00FF00"
    status_suffix = " (PAUSED)" if is_paused else ""
    
    Gumps.AddHtml(gd, 20, 38, 100, 20, "<BASEFONT COLOR=#CCCCCC>Session Time:</BASEFONT>", False, False)
    Gumps.AddHtml(gd, 115, 38, 115, 20, f"<BASEFONT COLOR={timer_color}><RIGHT>{runtime_str}{status_suffix}</RIGHT></BASEFONT>", False, False)
    
    y_offset = 65
    
    # --- SECTION 1: COMMON WOODS ---
    Gumps.AddHtml(gd, 20, y_offset, 210, 20, "<BASEFONT COLOR=#FFD700><B>[ COMMON WOODS ]</B></BASEFONT>", False, False)
    y_offset += 20
    
    for resource, count in common_woods_tracked.items():
        Gumps.AddHtml(gd, 20, y_offset, 140, 20, f"<BASEFONT COLOR=#FFFFFF>{resource}:</BASEFONT>", False, False)
        color = "#00FF00" if count > 0 else "#AAAAAA"
        Gumps.AddHtml(gd, 160, y_offset, 70, 20, f"<BASEFONT COLOR={color}><RIGHT>{count}</RIGHT></BASEFONT>", False, False)
        y_offset += 20
        
    y_offset += 5 
    
    # --- SECTION 2: RARE EXOTICS ---
    Gumps.AddHtml(gd, 20, y_offset, 210, 20, "<BASEFONT COLOR=#00FFFF><B>[ RARE EXOTICS ]</B></BASEFONT>", False, False)
    y_offset += 20
    
    for resource, count in rare_woods_tracked.items():
        Gumps.AddHtml(gd, 20, y_offset, 140, 20, f"<BASEFONT COLOR=#FFFFFF>{resource}:</BASEFONT>", False, False)
        color = "#00FF00" if count > 0 else "#AAAAAA"
        Gumps.AddHtml(gd, 160, y_offset, 70, 20, f"<BASEFONT COLOR={color}><RIGHT>{count}</RIGHT></BASEFONT>", False, False)
        y_offset += 20

    y_offset += 5

    # --- SECTION 3: SPECIAL ITEMS ---
    Gumps.AddHtml(gd, 20, y_offset, 210, 20, "<BASEFONT COLOR=#FF69B4><B>[ SPECIAL ITEMS ]</B></BASEFONT>", False, False)
    y_offset += 20
    
    for resource, count in special_items_tracked.items():
        Gumps.AddHtml(gd, 20, y_offset, 140, 20, f"<BASEFONT COLOR=#FFFFFF>{resource}:</BASEFONT>", False, False)
        color = "#00FF00" if count > 0 else "#AAAAAA"
        Gumps.AddHtml(gd, 160, y_offset, 70, 20, f"<BASEFONT COLOR={color}><RIGHT>{count}</RIGHT></BASEFONT>", False, False)
        y_offset += 20

    y_offset += 5

    # --- SECTION 4: BEETLE WEIGHTS ---
    Gumps.AddHtml(gd, 20, y_offset, 210, 20, "<BASEFONT COLOR=#FFA500><B>[ BEETLE WEIGHTS ]</B></BASEFONT>", False, False)
    y_offset += 20

    if number_of_beetles_to_use == 0:
        Gumps.AddHtml(gd, 20, y_offset, 210, 20, "<BASEFONT COLOR=#FF4444>No beetles detected</BASEFONT>", False, False)
    else:
        for i in range(number_of_beetles_to_use):
            b_name = globals().get(f'beetle{i+1}_name', f'Beetle {i+1}')
            b_weight = globals().get(f'beetle{i+1}_weight', 0)
            
            # Color-code weight: Red if full, Yellow if >= 80% full, Green otherwise
            if b_weight >= max_beetle_weight:
                w_color = "#FF4444"
            elif b_weight >= (max_beetle_weight * 0.8):
                w_color = "#FFFF00"
            else:
                w_color = "#00FF00"

            Gumps.AddHtml(gd, 20, y_offset, 130, 20, f"<BASEFONT COLOR=#FFFFFF>{b_name}:</BASEFONT>", False, False)
            Gumps.AddHtml(gd, 150, y_offset, 80, 20, f"<BASEFONT COLOR={w_color}><RIGHT>{int(b_weight)}/{max_beetle_weight}</RIGHT></BASEFONT>", False, False)
            y_offset += 20
    
    y_offset += 10
    btn_label = "RESUME" if is_paused else "PAUSE"
    btn_color = "#00FF00" if is_paused else "#FFA500"
    
    # Button ID 1 triggers pause/resume toggle
    Gumps.AddButton(gd, 65, y_offset, 4005, 4007, 1, 1, 0)
    Gumps.AddHtml(gd, 100, y_offset + 2, 100, 20, f"<BASEFONT COLOR={btn_color}><B>{btn_label}</B></BASEFONT>", False, False)
        
    Gumps.SendGump(gd.gumpId, Player.Serial, 100, 100, gd.gumpDefinition, gd.gumpStrings)
    
#draw initial gump
draw_lumber_gump()
# Equip your axe if not already equipped, and grab its exact integer serial
left_hand = Player.GetItemOnLayer('LeftHand')
if not left_hand:
    Player.HeadMessage(2125, 'No axe found in hand! Equipping...')
    Player.EquipItem(AXE_SERIAL)
    Misc.Pause(600)
    left_hand = Player.GetItemOnLayer('LeftHand')

active_axe_serial = left_hand.Serial if left_hand else AXE_SERIAL

def check_gump_buttons():
    global is_paused, paused_elapsed, pause_started_at
    gdata = Gumps.GetGumpData(887766)
    if gdata and gdata.buttonid == 1:
        # Reset buttonid immediately so it doesn't re-trigger
        gdata.buttonid = -1
        is_paused = not is_paused
        
        if is_paused:
            pause_started_at = time.time()
            Player.HeadMessage(53, "Lumberjacking PAUSED")
        else:
            if pause_started_at is not None:
                paused_elapsed += (time.time() - pause_started_at)
                pause_started_at = None
            Player.HeadMessage(68, "Lumberjacking RESUMED")
            
        draw_lumber_gump()
        
# Chop trees as you run up against them, until you are too heavy.
while True:
    check_gump_buttons()
    
    if is_paused:
        # Keep gump rendered without advancing timer or chopping
        if time.time() - last_gump_update >= 1.0:
            draw_lumber_gump()
        Misc.Pause(200)
        continue

    if time.time() - last_gump_update >= 1.0:
        draw_lumber_gump()
      
    if watch_health:
        if debug_mode == True:
            Player.HeadMessage(2125, "checking health from chopping loop!")
        check_health()

    if Journal.SearchByType("There's not enough wood here to harvest.", 'System'):
        x, y = Player.Position.X, Player.Position.Y 
        Player.HeadMessage(2125, "Tree is empty!!")
        Journal.Clear()
        while Player.Position.X == x and Player.Position.Y == y:
            Misc.Pause(150)
        Misc.Pause(500)
    else:
        Target.TargetResource(active_axe_serial, "wood")
        Misc.Pause(1000)
    
    if Journal.SearchByType('You have found a parasitic plant', 'System'):
        m = Journal.GetLineText('You have found a parasitic plant', False)
        Player.HeadMessage(1266, m)
        Journal.Clear(m)    
  
   # if debug_mode == True:
   #     for serial in beetle_info:
   #         Misc.SendMessage(f"Detected beetle: (serial: {hex(serial)})")
    
    # If getting heavy, chop up the logs.
    if Player.Weight >= start_chopping_logs_weight:
        #Misc.SendMessage("Heavy, chopping logs...")
        Player.HeadMessage(2125, 'Heavy, chopping logs if needed then dumping to beetle')
        #chop_logs()
        process_backpack_logs()
        move_resources()
        Misc.Pause(600)
    # Stop chopping trees when beetles are full.
    if all_beetles_full == True:
        Player.HeadMessage(2125, 'All beetles full! Go unload and get back to it!')
        break
