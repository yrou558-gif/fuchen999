# game_logic.py（核心遊戲邏輯模組）
import random
import copy
from game_data import ECOLOGY_CARDS, CULTURE_CARDS, SKILL_CARDS, EVENT_CARDS

PLAYER_COLORS = ["#e63946", "#457b9d", "#e9c46a", "#2a9d8f"]
PLAYER_TITLES = ["紅隊規劃師", "藍隊規劃師", "黃隊規劃師", "綠隊規劃師"]


class TainanBoardGame:
    def __init__(self, num_players=2):
        self.num_players = max(2, min(4, int(num_players)))
        self.round_num = 1
        self.current_player_idx = 0
        self.game_over = False
        self.logs = []
        self.last_animation = None
        # 建立 48 張主牌堆 (19生態 + 19文化 + 10技能)
        self.main_deck = (
            copy.deepcopy(ECOLOGY_CARDS)
            + copy.deepcopy(CULTURE_CARDS)
            + copy.deepcopy(SKILL_CARDS)
        )
        random.shuffle(self.main_deck)
        # 建立 21 張事件牌堆
        self.event_deck = copy.deepcopy(EVENT_CARDS)
        self.event_discard = []
        random.shuffle(self.event_deck)
        self.current_event = None
        # 初始化玩家
        self.players = []
        for i in range(self.num_players):
            hand = [self.main_deck.pop() for _ in range(3)]
            self.players.append(
                {
                    "id": i,
                    "name": f"玩家 {i+1}（{PLAYER_TITLES[i]}）",
                    "color": PLAYER_COLORS[i],
                    "eco_score": 0,
                    "cul_score": 0,
                    "hand": hand,
                    "territory": [],
                    "eliminated": False,
                    "total_score": 0,
                }
            )
        self.add_log(
            f"遊戲開始！共 {self.num_players} 位規劃師加入府城發展大戰。主牌堆剩餘 {len(self.main_deck)} 張。"
        )

    def add_log(self, msg):
        self.logs.insert(0, f"[第 {self.round_num} 輪] {msg}")
        if len(self.logs) > 30:
            self.logs.pop()

    def draw_event_card(self):
        if not self.event_deck:
            self.event_deck = copy.deepcopy(self.event_discard)
            self.event_discard = []
            random.shuffle(self.event_deck)
        card = self.event_deck.pop()
        self.event_discard.append(card)
        self.current_event = card
        return card

    def apply_event_effect(self, event_card):
        eff = event_card["effect"]
        self.add_log(f"🎲 翻開事件卡【{event_card['name']}】：{event_card['desc']}")
        if eff == "bird_migration":
            for p in self.players:
                has_eco = any(c["type"] == "ecology" for c in p["territory"])
                if has_eco:
                    p["eco_score"] += 2
                else:
                    p["eco_score"] -= 1
        elif eff == "winter_drought":
            for p in self.players:
                has_reservoir = any("水庫" in c["name"] for c in p["territory"])
                if not has_reservoir:
                    p["eco_score"] -= 2
        elif eff == "centennial_festival":
            max_cul = max(p["cul_score"] for p in self.players)
            for p in self.players:
                if p["cul_score"] == max_cul:
                    p["cul_score"] += 3
                    p["eco_score"] -= 1
        elif eff == "water_inspection":
            for p in self.players:
                if p["eco_score"] < 6:
                    p["cul_score"] -= 2
                elif p["eco_score"] > 10:
                    p["cul_score"] += 2
        elif eff == "summer_flood":
            for p in self.players:
                has_wetland = any(
                    ("濕地" in c["name"] or "潟湖" in c["name"]) for c in p["territory"]
                )
                p["cul_score"] -= 1
                if not has_wetland:
                    p["eco_score"] -= 1
        elif eff == "eco_tourism_award":
            for p in self.players:
                eco_cnt = sum(1 for c in p["territory"] if c["type"] == "ecology")
                cul_cnt = sum(1 for c in p["territory"] if c["type"] == "culture")
                if eco_cnt >= 2 and cul_cnt >= 2:
                    p["eco_score"] += 2
                    p["cul_score"] += 2
        elif eff == "invasive_species":
            max_eco = max(p["eco_score"] for p in self.players)
            for p in self.players:
                if p["eco_score"] == max_eco:
                    p["eco_score"] -= 2
        elif eff == "orchid_exhibition":
            for p in self.players:
                p["cul_score"] += 1
                p["eco_score"] += 1
        elif eff == "power_shortage":
            for p in self.players:
                if p["cul_score"] > 10:
                    p["eco_score"] -= 2
        elif eff in ("beach_cleanup", "tsmc_green_csr"):
            min_eco = min(p["eco_score"] for p in self.players)
            for p in self.players:
                if p["eco_score"] == min_eco:
                    p["eco_score"] += 3
        elif eff == "yanshui_fireworks":
            for p in self.players:
                has_temple = any(
                    ("廟" in c["name"] or "宮" in c["name"]) for c in p["territory"]
                )
                if has_temple:
                    p["cul_score"] += 3
                p["eco_score"] -= 1
        elif eff == "beef_soup_craze":
            for p in self.players:
                has_street = any(
                    ("街" in c["name"] or "百貨" in c["name"] or "赤嵌" in c["name"])
                    for c in p["territory"]
                )
                if has_street:
                    p["cul_score"] += 2
                else:
                    p["eco_score"] -= 1
        elif eff == "spoonbill_record":
            for p in self.players:
                has_qigu = any(
                    (
                        "七股" in c["name"]
                        or "鹽" in c["name"]
                        or "黑面琵鷺" in c["name"]
                    )
                    for c in p["territory"]
                )
                if has_qigu:
                    p["eco_score"] += 3
        elif eff == "jacana_success":
            for p in self.players:
                has_farm = any(
                    (
                        "水雉" in c["name"]
                        or "農場" in c["name"]
                        or "果園" in c["name"]
                        or "芒果" in c["name"]
                    )
                    for c in p["territory"]
                )
                if has_farm:
                    p["eco_score"] += 2
                    p["cul_score"] += 1
        elif eff == "river_flood_alert":
            for p in self.players:
                has_res = any("水庫" in c["name"] for c in p["territory"])
                if has_res:
                    p["eco_score"] += 1
                else:
                    p["eco_score"] -= 1
        elif eff == "monument_repair":
            for p in self.players:
                cul_cnt = sum(1 for c in p["territory"] if c["type"] == "culture")
                if cul_cnt >= 3:
                    p["cul_score"] += 2
        elif eff == "boat_overload":
            for p in self.players:
                has_mangrove = any(
                    ("四草" in c["name"] or "雙春" in c["name"]) for c in p["territory"]
                )
                if has_mangrove:
                    p["cul_score"] += 2
                    p["eco_score"] -= 2
        elif eff == "michelin_food_fest":
            for p in self.players:
                p["cul_score"] += 2
        elif eff == "typhoon_hit":
            for p in self.players:
                has_prot = any(
                    ("保護區" in c["name"] or "水庫" in c["name"])
                    for c in p["territory"]
                )
                p["cul_score"] -= 1
                p["eco_score"] -= 1 if has_prot else 2
        elif eff == "tainan_marathon":
            for p in self.players:
                p["cul_score"] += 2
                p["eco_score"] -= 1

    def play_card(self, card_index, target_player_id=None):
        if self.game_over:
            return {"error": "遊戲已經結束"}
        player = self.players[self.current_player_idx]
        if card_index < 0 or card_index >= len(player["hand"]):
            return {"error": "無效的手牌選擇"}
        card = player["hand"].pop(card_index)
        anim_info = {
            "type": card["type"],
            "player_id": player["id"],
            "target_id": target_player_id,
            "card": card,
            "event_triggered": None,
        }
        # 1. 打出地景卡（生態或文化）
        if card["type"] in ("ecology", "culture"):
            player["eco_score"] += card["eco"]
            player["cul_score"] += card["cul"]
            player["territory"].append(card)
            self.add_log(
                f"{player['name']} 建設了【{card['name']}】（生態 {card['eco']:+d} / 文化 {card['cul']:+d}）"
            )
        # 2. 打出技能卡
        elif card["type"] == "skill":
            eff = card["effect"]
            if eff == "drought_attack":
                for p in self.players:
                    if p["id"] != player["id"]:
                        p["eco_score"] -= 2
                self.add_log(
                    f"⚡ {player['name']} 發動【{card['name']}】，全體對手生態分 -2！"
                )
            else:
                if target_player_id is None or target_player_id == player["id"]:
                    player["hand"].insert(card_index, card)
                    return {"error": "請先選擇一位對手作為技能目標！"}
                target = self.players[int(target_player_id)]
                self._apply_single_skill(player, target, card)
        # 3. 從主牌堆補 1 張牌
        if self.main_deck:
            drawn = self.main_deck.pop()
            player["hand"].append(drawn)
        # 4. 切換下一位玩家；若全體走完一圈（一輪結束），翻開事件卡
        next_idx = (self.current_player_idx + 1) % self.num_players
        if next_idx == 0:
            evt = self.draw_event_card()
            self.apply_event_effect(evt)
            anim_info["event_triggered"] = evt
            self.round_num += 1
        self.current_player_idx = next_idx
        # 5. 檢查主牌堆是否抽光 -> 結束判定
        if len(self.main_deck) == 0:
            self.finish_game()
        self.last_animation = anim_info
        return self.get_state()

    def _apply_single_skill(self, actor, target, card):
        eff = card["effect"]
        if eff == "dev_project":
            target["eco_score"] -= 3
            actor["cul_score"] += 2
        elif eff == "illegal_dump":
            target["eco_score"] -= 6
        elif eff == "trash_siege":
            target["eco_score"] -= 4
        elif eff == "light_pollution":
            target["cul_score"] -= 3
            actor["eco_score"] += 1
        elif eff == "illegal_market":
            target["eco_score"] -= 2
            target["cul_score"] -= 2
        elif eff == "malicious_report":
            target["cul_score"] -= 3
        elif eff == "steal_tourists":
            target["cul_score"] -= 2
            actor["cul_score"] += 2
        elif eff == "protest_destroy":
            cul_cards = [c for c in target["territory"] if c["type"] == "culture"]
            if cul_cards:
                highest = max(cul_cards, key=lambda x: x["cul"])
                target["territory"].remove(highest)
                target["cul_score"] -= highest["cul"]
                target["eco_score"] -= highest["eco"]
                self.add_log(
                    f"⚡ {actor['name']} 發動【{card['name']}】，拆除了 {target['name']} 的【{highest['name']}】！"
                )
                return
            else:
                target["cul_score"] -= 2
        elif eff == "audit_skip":
            if target["eco_score"] < 6:
                target["cul_score"] -= 2
                target["eco_score"] -= 1
        self.add_log(
            f"⚡ {actor['name']} 對 {target['name']} 使出【{card['name']}】！（{card['desc']}）"
        )

    def finish_game(self):
        self.game_over = True
        for p in self.players:
            p["total_score"] = p["cul_score"] + p["eco_score"]
            # 核心防呆機制：生態分低於 5 分直接淘汰
            if p["eco_score"] < 5:
                p["eliminated"] = True
        survivors = [p for p in self.players if not p["eliminated"]]
        if survivors:
            winner = max(survivors, key=lambda x: (x["total_score"], x["eco_score"]))
            self.add_log(
                f"🏆 遊戲結束！最終贏家是【{winner['name']}】（總分 {winner['total_score']} 分）！"
            )
        else:
            self.add_log("💀 遊戲結束！所有玩家的生態分皆低於 5 分，全體遭到環保淘汰！")

    def get_state(self):
        ranking = sorted(
            self.players,
            key=lambda p: (not p["eliminated"], p["total_score"], p["eco_score"]),
            reverse=True,
        )
        return {
            "num_players": self.num_players,
            "round_num": self.round_num,
            "current_player_idx": self.current_player_idx,
            "main_deck_count": len(self.main_deck),
            "event_deck_count": len(self.event_deck),
            "current_event": self.current_event,
            "players": self.players,
            "ranking": ranking,
            "game_over": self.game_over,
            "logs": self.logs,
            "last_animation": self.last_animation,
        }
