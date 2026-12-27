# Created for Eldergate's Hawkeye focused class
# Will scan nearby targets, find the closest to you, will then honor the target,
# ready Lightning Strike if you have the Mana for it, then Hunter's Mark the target.


from System.Collections.Generic import List
from System import Byte

# --- CONFIGURATION ---
MAX_RANGE = 10            # Max tile distance to search for enemies
MIN_MANA_LS = 10          # Minimum mana required to trigger Lightning Strike
EXCLUDE_HUMANS = True     # True = skips player body types (400/401/605/606)
HUNTERS_MARK_HUE = 0x002B # Target body hue when Hunter's Mark is active

def get_nearest_enemy():
    enemy_filter = Mobiles.Filter()
    enemy_filter.Enabled = True
    enemy_filter.RangeMax = MAX_RANGE
    enemy_filter.CheckLineOfSight = True
    # Notorieties: 3 = Gray/Attackable, 4 = Criminal, 5 = Enemy, 6 = Murderer
    enemy_filter.Notorieties = List[Byte](bytes([3, 4, 5, 6]))

    if EXCLUDE_HUMANS:
        enemy_filter.IsHuman = 0  # 0 = Non-human only, -1 = Any

    enemies = Mobiles.ApplyFilter(enemy_filter)
    if not enemies:
        return None

    # Sort by distance to Player and return the closest
    enemies.Sort(lambda a, b: Player.DistanceTo(a).CompareTo(Player.DistanceTo(b)))
    return enemies[0]

def main():
    # 1. Acquire nearest non-player enemy
    target = get_nearest_enemy()
    if target is None:
        Misc.SendMessage("No valid enemy in range.", 33)
        return

    Target.SetLast(target)

    # Honor target FIRST 
    if not Player.BuffsExist("Perfection") and not Player.BuffsExist("Honored"):
        Player.InvokeVirtue("Honor")
        if Target.WaitForTarget(1000, False):
            Target.TargetExecute(target)
            Misc.Pause(250)

    # Check Lightning Strike & Mana
    ls_active = Player.BuffsExist("Lighting Strike") or Player.BuffsExist("Lightning Strike")
    if not ls_active and Player.Mana >= MIN_MANA_LS:
        Spells.CastBushido("Lightning Strike")
        Misc.Pause(250)

    # Check target hue for Hunter's Mark (0x002B) and apply if missing
    current_target = Mobiles.FindBySerial(target.Serial)
    if current_target and current_target.Hue != HUNTERS_MARK_HUE:
        Player.ChatSay(690, "[archer mark")
        Target.WaitForTarget(2000, False)
        Target.TargetExecute(current_target)
        pass

    # NOW ATTACK!!!
    Player.Attack(target)

main()