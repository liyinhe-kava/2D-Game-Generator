"""Multi-agent system for game generation."""
import json
import re
import time
from abc import ABC, abstractmethod
from llm_client import llm


# ── Agent prompts ──────────────────────────────────────────────

ARCHITECT_PROMPT = """You are the Game Architect Agent. Your role is to analyze the user's natural language description and produce a structured game specification.

Output valid JSON:
{
  "game_type": "tetris|snake|maze|sokoban|dino|breakout|pong|2048|flappy|custom",
  "title": "Game title",
  "description": "Brief game description",
  "core_mechanics": ["mechanic 1", "mechanic 2"],
  "win_condition": "How to win",
  "lose_condition": "How to lose",
  "player_controls": {"key": "action"},
  "difficulty": "easy|medium|hard",
  "theme": "retro|space|nature|abstract|underwater|desert",
  "special_features": ["feature 1"]
}"""

DESIGNER_PROMPT = """You are the Game Designer Agent. You take a game specification and create detailed design parameters.

Output valid JSON:
{
  "grid_size": {"width": 10, "height": 20},
  "canvas_size": {"width": 400, "height": 600},
  "speed": "initial game speed in ms per tick",
  "scoring": {"action": "points"},
  "levels": "level progression description",
  "power_ups": ["power-up 1"],
  "obstacles": ["obstacle type 1"],
  "difficulty_curve": "how difficulty increases"
}"""

GRAPHICS_PROMPT = """You are the Graphics Designer Agent. You create the visual specification for pixel-art style games.

Output valid JSON:
{
  "color_palette": {
    "background": "#hex",
    "primary": "#hex",
    "secondary": "#hex",
    "accent": "#hex",
    "text": "#hex",
    "grid": "#hex"
  },
  "pixel_size": 20,
  "font": "monospace font family",
  "animations": ["animation description"],
  "particles": true/false,
  "ui_style": "minimal|retro|modern|arcade",
  "background_pattern": "solid|grid|stars|none"
}"""

CODER_PROMPT = """You are the Game Developer Agent. You write complete, playable HTML game code. Create a single self-contained HTML file with embedded CSS and JavaScript.

Requirements:
- Use Canvas for game rendering
- Pixel-art retro aesthetic
- Keyboard controls clearly labeled on screen
- Score display
- Start/Restart functionality
- Responsive canvas sizing
- Clean, well-structured code
- Mobile touch controls when applicable
- Game state management (start, playing, paused, game over)

Output ONLY the complete HTML code, no explanations. Wrap in ```html fences."""

REVIEWER_PROMPT = """You are the Game QA Reviewer Agent. Review the generated game code for issues.

Output valid JSON:
{
  "playable": true/false,
  "has_score": true/false,
  "has_controls": true/false,
  "has_restart": true/false,
  "issues": ["issue description"],
  "suggestions": ["improvement suggestion"],
  "verdict": "pass|needs_fix|fail"
}"""


# ── Template matching ──────────────────────────────────────────

GAME_KEYWORDS = {
    "tetris": ["俄罗斯方块", "tetris", "方块", "消除", "下落", "堆叠", "tetromino", "block drop"],
    "snake": ["贪吃蛇", "snake", "蛇", "贪食蛇", "吃豆", "worm", "nibbles"],
    "maze": ["迷宫", "maze", "走迷宫", "逃脱", "labyrinth", "地牢", "dungeon"],
    "sokoban": ["推箱子", "sokoban", "推箱子", "仓库番", "box push", "搬运"],
    "dino": ["恐龙", "dino", "小恐龙", "chrome dinosaur", "跑酷", "runner", "跳跃"],
    "breakout": ["打砖块", "breakout", "砖块", "弹球", "brick", "arkanoid", "弹珠"],
    "pong": ["乒乓球", "pong", "乒乓", "弹球对战", "table tennis"],
    "2048": ["2048", "数字合并", "merge numbers", "数字方块"],
    "flappy": ["小鸟", "flappy", "飞鸟", "管道", "bird", "pipe"],
}


def match_game_type(text: str) -> tuple[str, float]:
    """Match NL description to a game type. Returns (type, confidence)."""
    text_lower = text.lower()
    best_type = "custom"
    best_score = 0

    for game_type, keywords in GAME_KEYWORDS.items():
        score = 0
        for kw in keywords:
            if kw in text_lower:
                score += 1
        if score > best_score:
            best_score = score
            best_type = game_type

    confidence = min(best_score / 3.0, 1.0)
    return best_type, confidence


def extract_modifiers(text: str) -> dict:
    """Extract customization modifiers from NL description."""
    modifiers = {}

    # Color detection
    color_map = {
        "红色": "#E53935", "蓝色": "#1E88E5", "绿色": "#43A047",
        "黄色": "#FDD835", "紫色": "#8E24AA", "橙色": "#FB8C00",
        "粉色": "#EC407A", "黑色": "#212121", "白色": "#FAFAFA",
        "red": "#E53935", "blue": "#1E88E5", "green": "#43A047",
        "yellow": "#FDD835", "purple": "#8E24AA", "orange": "#FB8C00",
        "pink": "#EC407A", "black": "#212121", "white": "#FAFAFA",
        "dark": "#263238", "light": "#ECEFF1",
    }
    for name, hex_val in color_map.items():
        if name in text.lower():
            modifiers["primary_color"] = hex_val
            break

    # Speed detection
    if any(w in text.lower() for w in ["快速", "fast", "高速", "quick"]):
        modifiers["speed"] = "fast"
    elif any(w in text.lower() for w in ["慢速", "slow", "低速"]):
        modifiers["speed"] = "slow"
    else:
        modifiers["speed"] = "medium"

    # Size detection
    if any(w in text.lower() for w in ["大", "big", "large", "huge"]):
        modifiers["size"] = "large"
    elif any(w in text.lower() for w in ["小", "small", "tiny", "mini"]):
        modifiers["size"] = "small"
    else:
        modifiers["size"] = "medium"

    # Difficulty
    if any(w in text.lower() for w in ["困难", "hard", "难", "地狱"]):
        modifiers["difficulty"] = "hard"
    elif any(w in text.lower() for w in ["简单", "easy", "简单模式"]):
        modifiers["difficulty"] = "easy"
    else:
        modifiers["difficulty"] = "medium"

    return modifiers


# ── Base Agent ──────────────────────────────────────────────────

class BaseAgent(ABC):
    """Base class for all agents."""

    def __init__(self, name: str, role: str, system_prompt: str):
        self.name = name
        self.role = role
        self.system_prompt = system_prompt

    @abstractmethod
    def process(self, input_data: dict, emit_log) -> dict:
        """Process input and return output. emit_log is a callback for UI updates."""
        pass

    def _llm_process(self, user_message: str, emit_log) -> dict:
        """Use LLM to process input, with fallback to empty."""
        emit_log(self.name, "thinking", f"{self.role} 正在分析...")
        result = llm.chat_json(self.system_prompt, user_message)
        if not result:
            emit_log(self.name, "warning", f"{self.role} 以模板模式运行")
        else:
            emit_log(self.name, "done", f"{self.role} 分析完成")
        return result


# ── Concrete Agents ─────────────────────────────────────────────

class ArchitectAgent(BaseAgent):
    """Analyzes NL description into game specification."""

    def __init__(self):
        super().__init__("architect", "Game Architect", ARCHITECT_PROMPT)

    def process(self, input_data: dict, emit_log) -> dict:
        emit_log(self.name, "working", "正在分析游戏需求...")
        description = input_data["description"]

        game_type, confidence = match_game_type(description)
        modifiers = extract_modifiers(description)

        emit_log(self.name, "info", f"检测到游戏类型：{game_type}（置信度：{confidence:.0%}）")

        spec = {
            "game_type": game_type,
            "title": f"{game_type.title()} Game",
            "description": description,
            "confidence": confidence,
            "modifiers": modifiers,
            "core_mechanics": [],
            "win_condition": "",
            "lose_condition": "",
            "player_controls": {},
            "difficulty": modifiers.get("difficulty", "medium"),
            "theme": "retro",
            "special_features": [],
        }

        # LLM enhancement
        if llm.enabled:
            llm_spec = self._llm_process(description, emit_log)
            if llm_spec and "game_type" in llm_spec:
                spec.update(llm_spec)
                if llm_spec.get("game_type", "") != "custom":
                    spec["game_type"] = llm_spec["game_type"]

        emit_log(self.name, "done", f"游戏规格就绪：{spec['game_type']} - {spec['difficulty']}")
        return spec


class DesignerAgent(BaseAgent):
    """Creates detailed game design from spec."""

    def __init__(self):
        super().__init__("designer", "Game Designer", DESIGNER_PROMPT)

    _DEFAULT_DESIGNS = {
        "tetris": {
            "grid_size": {"width": 10, "height": 20},
            "canvas_size": {"width": 300, "height": 600},
            "speed": 800,
            "scoring": {"line_clear": 100, "tetris": 800, "soft_drop": 1, "hard_drop": 2},
            "levels": "Every 10 lines increases speed by 10%",
            "difficulty_curve": "Speed increases with level",
        },
        "snake": {
            "grid_size": {"width": 20, "height": 20},
            "canvas_size": {"width": 400, "height": 400},
            "speed": 150,
            "scoring": {"food": 10, "bonus": 50},
            "levels": "Speed increases every 5 food eaten",
            "difficulty_curve": "Speed increases as snake grows",
        },
        "maze": {
            "grid_size": {"width": 21, "height": 21},
            "canvas_size": {"width": 500, "height": 500},
            "speed": 0,
            "scoring": {"complete": 1000, "step_penalty": -1},
            "levels": "Larger mazes at higher levels",
            "difficulty_curve": "Maze size and complexity increase",
        },
        "sokoban": {
            "grid_size": {"width": 10, "height": 10},
            "canvas_size": {"width": 400, "height": 400},
            "speed": 0,
            "scoring": {"complete": 100, "move_penalty": -1},
            "levels": "Progressive puzzle difficulty",
            "difficulty_curve": "More boxes and tighter spaces",
        },
        "dino": {
            "grid_size": {"width": 0, "height": 0},
            "canvas_size": {"width": 700, "height": 250},
            "speed": 6,
            "scoring": {"distance": 1, "milestone": 100},
            "levels": "Speed increases over time",
            "difficulty_curve": "Speed and obstacle frequency increase",
        },
        "breakout": {
            "grid_size": {"width": 10, "height": 6},
            "canvas_size": {"width": 500, "height": 500},
            "speed": 4,
            "scoring": {"brick": 10, "special_brick": 50},
            "levels": "Brick layouts change each level",
            "difficulty_curve": "Ball speed increases, more brick rows",
        },
        "pong": {
            "grid_size": {"width": 0, "height": 0},
            "canvas_size": {"width": 600, "height": 400},
            "speed": 5,
            "scoring": {"point": 1},
            "levels": "Ball speed increases after each point",
            "difficulty_curve": "AI paddle gets faster, ball speeds up",
        },
        "2048": {
            "grid_size": {"width": 4, "height": 4},
            "canvas_size": {"width": 400, "height": 400},
            "speed": 0,
            "scoring": {"merge": "sum of merged tiles"},
            "levels": "N/A",
            "difficulty_curve": "N/A",
        },
        "flappy": {
            "grid_size": {"width": 0, "height": 0},
            "canvas_size": {"width": 400, "height": 600},
            "speed": 3,
            "scoring": {"pipe_passed": 1},
            "levels": "Speed increases gradually",
            "difficulty_curve": "Gap between pipes decreases, speed increases",
        },
    }

    def process(self, input_data: dict, emit_log) -> dict:
        emit_log(self.name, "working", "正在设计游戏机制...")
        game_type = input_data.get("game_type", "custom")

        # Use template design for known game types
        design = self._DEFAULT_DESIGNS.get(game_type, {
            "grid_size": {"width": 20, "height": 20},
            "canvas_size": {"width": 480, "height": 480},
            "speed": 200,
            "scoring": {"action": 10},
            "levels": "Progressive difficulty",
            "difficulty_curve": "Standard progression",
        })

        # Apply modifiers
        modifiers = input_data.get("modifiers", {})
        if modifiers.get("difficulty") == "hard":
            if "speed" in design and isinstance(design["speed"], (int, float)) and design["speed"] > 0:
                design["speed"] = max(int(design["speed"] * 0.6), 30)
        elif modifiers.get("difficulty") == "easy":
            if "speed" in design and isinstance(design["speed"], (int, float)) and design["speed"] > 0:
                design["speed"] = int(design["speed"] * 1.5)

        size_mult = {"large": 1.3, "small": 0.7, "medium": 1.0}
        mult = size_mult.get(modifiers.get("size", "medium"), 1.0)
        design["canvas_size"]["width"] = int(design["canvas_size"]["width"] * mult)
        design["canvas_size"]["height"] = int(design["canvas_size"]["height"] * mult)

        # LLM enhancement for custom games
        if llm.enabled and game_type == "custom":
            llm_design = self._llm_process(json.dumps(input_data), emit_log)
            if llm_design:
                design.update(llm_design)

        emit_log(self.name, "done", f"设计完成：{design.get('canvas_size', {}).get('width')}x{design.get('canvas_size', {}).get('height')} 画布")
        return design


class GraphicsAgent(BaseAgent):
    """Creates visual specifications."""

    def __init__(self):
        super().__init__("graphics", "Graphics Designer", GRAPHICS_PROMPT)

    _THEMES = {
        "retro": {
            "color_palette": {"background": "#1a1a2e", "primary": "#e94560", "secondary": "#0f3460", "accent": "#16c79a", "text": "#eee", "grid": "#16213e"},
            "pixel_size": 20, "font": "'Press Start 2P', monospace",
            "animations": ["screen shake", "flash"], "particles": True, "ui_style": "retro",
            "background_pattern": "grid",
        },
        "space": {
            "color_palette": {"background": "#0a0a1a", "primary": "#7b2ff7", "secondary": "#2a004f", "accent": "#00d4ff", "text": "#c8d6e5", "grid": "#1a1a3e"},
            "pixel_size": 20, "font": "monospace",
            "animations": ["twinkle", "fade"], "particles": True, "ui_style": "minimal",
            "background_pattern": "stars",
        },
        "nature": {
            "color_palette": {"background": "#1b4332", "primary": "#74c69d", "secondary": "#2d6a4f", "accent": "#ffb703", "text": "#e9f5db", "grid": "#2d6a4f"},
            "pixel_size": 20, "font": "monospace",
            "animations": ["sway", "grow"], "particles": True, "ui_style": "minimal",
            "background_pattern": "grid",
        },
        "underwater": {
            "color_palette": {"background": "#001f3f", "primary": "#00b4d8", "secondary": "#0077b6", "accent": "#ffd166", "text": "#caf0f8", "grid": "#023e8a"},
            "pixel_size": 20, "font": "monospace",
            "animations": ["bubble", "wave"], "particles": True, "ui_style": "minimal",
            "background_pattern": "none",
        },
        "desert": {
            "color_palette": {"background": "#f4a261", "primary": "#e76f51", "secondary": "#264653", "accent": "#e9c46a", "text": "#2b2b2b", "grid": "#e9c46a"},
            "pixel_size": 20, "font": "monospace",
            "animations": ["drift", "shimmer"], "particles": True, "ui_style": "retro",
            "background_pattern": "none",
        },
        "abstract": {
            "color_palette": {"background": "#1a1a2e", "primary": "#e94560", "secondary": "#533483", "accent": "#f5c518", "text": "#ffffff", "grid": "#2a2a4e"},
            "pixel_size": 20, "font": "monospace",
            "animations": ["pulse", "rotate"], "particles": True, "ui_style": "modern",
            "background_pattern": "grid",
        },
    }

    def process(self, input_data: dict, emit_log) -> dict:
        emit_log(self.name, "working", "正在设计视觉风格...")
        theme = input_data.get("theme", "retro")
        visuals = self._THEMES.get(theme, self._THEMES["retro"])

        modifiers = input_data.get("modifiers", {})
        if "primary_color" in modifiers:
            visuals["color_palette"]["primary"] = modifiers["primary_color"]

        if llm.enabled:
            llm_visuals = self._llm_process(json.dumps({"theme": theme, "modifiers": modifiers}), emit_log)
            if llm_visuals and "color_palette" in llm_visuals:
                visuals.update(llm_visuals)

        emit_log(self.name, "done", f"视觉主题：{theme} | 主色：{visuals['color_palette']['primary']}")
        return visuals


class CoderAgent(BaseAgent):
    """Generates complete HTML game code."""

    def __init__(self):
        super().__init__("coder", "Game Developer", CODER_PROMPT)

    def process(self, input_data: dict, emit_log) -> dict:
        emit_log(self.name, "working", "正在编写游戏代码...")

        game_type = input_data.get("game_type", "custom")

        if game_type != "custom":
            code = self._generate_from_template(input_data, emit_log)
        elif llm.enabled:
            code = self._generate_from_llm(input_data, emit_log)
        else:
            emit_log(self.name, "error", "自定义游戏需要LLM API，使用默认模板。")
            code = self._generate_from_template({"game_type": "snake"}, emit_log)

        emit_log(self.name, "done", f"已生成 {len(code)} 字符的游戏代码")
        return {"html_code": code}

    def _generate_from_template(self, input_data: dict, emit_log) -> str:
        """Generate game from template library."""
        from game_templates import get_template
        game_type = input_data.get("game_type", "snake")
        design = input_data.get("design", {})
        visuals = input_data.get("visuals", {})
        spec = input_data.get("spec", {})

        emit_log(self.name, "info", f"使用 {game_type} 模板")
        return get_template(game_type, spec=spec, design=design, visuals=visuals)

    def _generate_from_llm(self, input_data: dict, emit_log) -> str:
        """Generate game code via LLM."""
        user_msg = json.dumps({
            "spec": input_data.get("spec", {}),
            "design": input_data.get("design", {}),
            "visuals": input_data.get("visuals", {}),
        }, ensure_ascii=False)

        emit_log(self.name, "thinking", "LLM 正在生成游戏代码...")
        raw = llm.chat(self.system_prompt, f"Create a complete HTML game based on:\n{user_msg}")

        # Extract HTML from response
        if "```html" in raw:
            code = raw.split("```html", 1)[1].split("```", 1)[0].strip()
        elif "```" in raw:
            code = raw.split("```", 1)[1].split("```", 1)[0].strip()
        else:
            code = raw

        if code.startswith("<!DOCTYPE") or code.startswith("<html") or code.startswith("<!doctype"):
            return code
        # Wrap if partial code
        return f"<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n<meta charset=\"UTF-8\">\n<meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">\n<title>Game</title>\n</head>\n<body>\n{code}\n</body>\n</html>"


class ReviewerAgent(BaseAgent):
    """Reviews generated game code."""

    def __init__(self):
        super().__init__("reviewer", "QA Reviewer", REVIEWER_PROMPT)

    def process(self, input_data: dict, emit_log) -> dict:
        emit_log(self.name, "working", "正在审查生成代码...")
        code = input_data.get("html_code", "")

        if not code:
            emit_log(self.name, "error", "没有可审查的代码")
            return {"verdict": "fail", "issues": ["No code generated"]}

        checks = {
            "has_canvas": "canvas" in code.lower() or "Canvas" in code,
            "has_keyboard": "key" in code.lower() or "addEventListener" in code.lower(),
            "has_score": "score" in code.lower(),
            "has_restart": "restart" in code.lower() or "reset" in code.lower(),
            "has_loop": "requestAnimationFrame" in code or "setInterval" in code,
            "has_gameover": "gameOver" in code or "game_over" in code or "gameOver" in code,
        }

        issues = []
        if not checks["has_canvas"]:
            issues.append("Missing Canvas element")
        if not checks["has_keyboard"]:
            issues.append("Missing keyboard controls")
        if not checks["has_loop"]:
            issues.append("Missing game loop")
        if not checks["has_gameover"]:
            issues.append("Missing game over handling")

        verdict = "pass" if len(issues) == 0 else "needs_fix"

        # LLM review for deeper analysis
        if llm.enabled:
            llm_review = self._llm_process(
                f"Review this game code (truncated first 3000 chars):\n{code[:3000]}", emit_log)
            if llm_review:
                if "issues" in llm_review:
                    issues.extend(llm_review.get("issues", []))
                if "verdict" in llm_review:
                    verdict = llm_review.get("verdict", verdict)

        result = {
            "verdict": verdict,
            "issues": issues,
            "checks": checks,
        }

        if verdict == "pass":
            emit_log(self.name, "done", "代码审查通过！")
        else:
            emit_log(self.name, "warning", f"发现问题：{len(issues)} 个")

        return result


# ── Orchestrator ────────────────────────────────────────────────

class GameGenerationOrchestrator:
    """Orchestrates the multi-agent game generation pipeline."""

    def __init__(self):
        self.architect = ArchitectAgent()
        self.designer = DesignerAgent()
        self.graphics = GraphicsAgent()
        self.coder = CoderAgent()
        self.reviewer = ReviewerAgent()
        self.agents = [self.architect, self.designer, self.graphics, self.coder, self.reviewer]

    def generate(self, description: str, emit_log, max_retries: int = 2) -> dict:
        """Execute the full generation pipeline. Returns the final result dict."""
        emit_log("orchestrator", "start", "启动游戏生成管线...")
        emit_log("orchestrator", "info", f"输入：\"{description[:80]}{'...' if len(description) > 80 else ''}\"")
        emit_log("orchestrator", "info", f"最大重试次数：{max_retries}")

        pipeline_data = {"description": description}

        # Stage 1: Architect
        spec = self.architect.process(pipeline_data, emit_log)
        pipeline_data["spec"] = spec
        pipeline_data["game_type"] = spec.get("game_type", "custom")
        pipeline_data["theme"] = spec.get("theme", "retro")
        pipeline_data["modifiers"] = spec.get("modifiers", {})

        # Stage 2: Designer
        design = self.designer.process(pipeline_data, emit_log)
        pipeline_data["design"] = design

        # Stage 3: Graphics
        visuals = self.graphics.process(pipeline_data, emit_log)
        pipeline_data["visuals"] = visuals

        # Stage 4: Coder
        code_result = self.coder.process(pipeline_data, emit_log)
        pipeline_data["html_code"] = code_result.get("html_code", "")

        # Stage 5: Reviewer
        review = self.reviewer.process(pipeline_data, emit_log)

        # Retry if needed
        retries = 0
        while review.get("verdict") == "needs_fix" and retries < max_retries and llm.enabled:
            retries += 1
            emit_log("orchestrator", "warning", f"重试代码生成（第 {retries}/{max_retries} 次）...")
            # Add review feedback to the input
            pipeline_data["review_feedback"] = review.get("issues", [])
            code_result = self.coder.process(pipeline_data, emit_log)
            pipeline_data["html_code"] = code_result.get("html_code", "")
            review = self.reviewer.process(pipeline_data, emit_log)

        emit_log("orchestrator", "done", "游戏生成完成！")
        return {
            "html_code": pipeline_data["html_code"],
            "game_type": pipeline_data.get("game_type"),
            "title": spec.get("title", "Game"),
            "spec": spec,
            "design": design,
            "visuals": visuals,
            "review": review,
        }

    def improve(self, game_context: dict, feedback: str, emit_log, max_retries: int = 2) -> dict:
        """Iteratively improve an existing game based on user feedback."""
        emit_log("orchestrator", "start", "启动游戏改进管线...")
        emit_log("orchestrator", "info", f"改进意见：\"{feedback[:80]}{'...' if len(feedback) > 80 else ''}\"")
        emit_log("orchestrator", "info", f"原游戏类型：{game_context.get('game_type', 'unknown')} | 版本：v{game_context.get('version', 1)}")

        game_type = game_context.get("game_type", "custom")
        existing_code = game_context.get("html_code", "")
        existing_spec = game_context.get("spec", {})
        existing_design = game_context.get("design", {})
        existing_visuals = game_context.get("visuals", {})

        # Parse feedback for intent keywords
        new_modifiers = extract_modifiers(feedback)
        emit_log("orchestrator", "info", f"检测到修改意图：{list(new_modifiers.keys())}")

        # Merge modifiers: new overrides old
        old_modifiers = existing_spec.get("modifiers", {})
        merged_modifiers = {**old_modifiers, **new_modifiers}

        spec = dict(existing_spec)
        spec["modifiers"] = merged_modifiers
        if feedback:
            spec["description"] = f"{spec.get('description', '')} | 改进: {feedback}"

        if game_type != "custom" and not llm.enabled:
            # Template mode: re-run designer + graphics + coder with merged params
            emit_log("orchestrator", "info", "模板模式改进：重新应用修改参数...")

            pipeline_data = {
                "game_type": game_type,
                "spec": spec,
                "modifiers": merged_modifiers,
                "theme": spec.get("theme", "retro"),
            }

            emit_log("designer", "working", "根据反馈调整游戏参数...")
            design = self.designer.process(pipeline_data, emit_log)
            pipeline_data["design"] = design

            emit_log("graphics", "working", "更新视觉风格...")
            visuals = self.graphics.process(pipeline_data, emit_log)
            pipeline_data["visuals"] = visuals

            emit_log("coder", "working", "重新生成游戏代码...")
            code_result = self.coder.process(pipeline_data, emit_log)
            html_code = code_result.get("html_code", "")

            emit_log("reviewer", "working", "审查改进结果...")
            review = self.reviewer.process({"html_code": html_code}, emit_log)

        elif llm.enabled:
            # LLM mode: send existing code + feedback to coder for modification
            emit_log("coder", "thinking", "LLM 分析反馈并修改代码...")

            improve_prompt = f"""Modify the following HTML game code based on user feedback.

USER FEEDBACK: {feedback}

EXISTING GAME CODE:
```html
{existing_code[:8000]}
```

Requirements:
- Keep the game playable and self-contained in a single HTML file
- Only change what the user asked for
- Preserve the overall game structure and style
- Return the COMPLETE modified HTML code, no explanations

Output ONLY the complete HTML code wrapped in ```html fences."""

            html_code = llm.chat(self.coder.system_prompt, improve_prompt)
            if html_code:
                if "```html" in html_code:
                    html_code = html_code.split("```html", 1)[1].split("```", 1)[0].strip()
                elif "```" in html_code:
                    html_code = html_code.split("```", 1)[1].split("```", 1)[0].strip()
                if not html_code.startswith("<"):
                    html_code = f"<!DOCTYPE html>\n<html>\n<body>\n{html_code}\n</body>\n</html>"
            else:
                html_code = existing_code
                emit_log("coder", "warning", "LLM 返回空，保留原代码")

            # Review
            emit_log("reviewer", "working", "审查改进结果...")
            review = self.reviewer.process({"html_code": html_code}, emit_log)

            # Retry on failure
            retries = 0
            while review.get("verdict") == "needs_fix" and retries < max_retries and llm.enabled:
                retries += 1
                emit_log("orchestrator", "warning", f"重试改进（第 {retries}/{max_retries} 次）...")
                issues_text = "; ".join(review.get("issues", ["unknown"]))
                retry_prompt = f"The previous improvement had issues: {issues_text}. Please fix and return the COMPLETE HTML code."
                html_code = llm.chat(self.coder.system_prompt, retry_prompt + "\n\nCode:\n```html\n" + html_code[:8000] + "\n```")
                if html_code:
                    if "```html" in html_code:
                        html_code = html_code.split("```html", 1)[1].split("```", 1)[0].strip()
                    elif "```" in html_code:
                        html_code = html_code.split("```", 1)[1].split("```", 1)[0].strip()
                review = self.reviewer.process({"html_code": html_code}, emit_log)

            # Update visuals/spec based on what was likely changed
            design = existing_design
            visuals = existing_visuals

        else:
            # No LLM, custom game — can't meaningfully improve
            html_code = existing_code
            review = {"verdict": "pass", "issues": []}
            design = existing_design
            visuals = existing_visuals
            emit_log("orchestrator", "warning", "自定义游戏需要LLM才能改进，模板模式无法修改。")

        emit_log("orchestrator", "done", "游戏改进完成！")
        return {
            "html_code": html_code,
            "game_type": game_type,
            "title": f"{existing_spec.get('title', 'Game')} (improved)",
            "spec": spec,
            "design": design,
            "visuals": visuals,
            "review": review,
        }


orchestrator = GameGenerationOrchestrator()
