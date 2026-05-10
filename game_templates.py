"""Complete HTML game templates for classic 2D pixel games.

Each template is a self-contained HTML file with embedded CSS and JavaScript.
Templates accept customization parameters for color, size, speed, etc.
"""

import json


def get_template(game_type: str, spec: dict = None, design: dict = None, visuals: dict = None) -> str:
    """Get a complete HTML game template by type, with customizations applied."""
    spec = spec or {}
    design = design or {}
    visuals = visuals or {}

    templates = {
        "tetris": _tetris_template,
        "snake": _snake_template,
        "maze": _maze_template,
        "sokoban": _sokoban_template,
        "dino": _dino_template,
        "breakout": _breakout_template,
        "pong": _pong_template,
        "2048": _2048_template,
        "flappy": _flappy_template,
    }

    fn = templates.get(game_type, _snake_template)
    return fn(spec, design, visuals)


def _apply_colors(html: str, visuals: dict) -> str:
    """Apply color palette to a template."""
    palette = visuals.get("color_palette", {})
    if not palette:
        return html
    for key, value in palette.items():
        placeholder = f"{{{{{key}}}}}"
        html = html.replace(placeholder, value)
    return html


# ═══════════════════════════════════════════════════════════════
# TETRIS
# ═══════════════════════════════════════════════════════════════

def _tetris_template(spec, design, visuals) -> str:
    palette = visuals.get("color_palette", {
        "background": "#1a1a2e", "primary": "#e94560", "secondary": "#0f3460",
        "accent": "#16c79a", "text": "#eee", "grid": "#16213e"
    })
    cw = design.get("canvas_size", {}).get("width", 300)
    ch = design.get("canvas_size", {}).get("height", 600)

    return f'''<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Tetris - 俄罗斯方块</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{
  background: {palette["background"]};
  display: flex; justify-content: center; align-items: center;
  height: 100vh; font-family: 'Courier New', monospace;
  overflow: hidden;
}}
.game-container {{
  display: flex; gap: 20px; align-items: flex-start;
  padding: 20px; background: {palette["grid"]};
  border-radius: 12px; box-shadow: 0 8px 32px rgba(0,0,0,0.5);
}}
#board {{ border: 3px solid {palette["primary"]}; border-radius: 4px; }}
.side-panel {{
  color: {palette["text"]}; text-align: center; min-width: 120px;
}}
.side-panel h2 {{ color: {palette["accent"]}; margin-bottom: 10px; font-size: 18px; }}
.side-panel .stat {{ font-size: 24px; margin: 8px 0; color: {palette["primary"]}; }}
.side-panel canvas {{ border: 2px solid {palette["secondary"]}; border-radius: 4px; }}
.controls {{ color: {palette["text"]}; font-size: 12px; margin-top: 10px; opacity: 0.7; }}
.btn {{
  display: block; width: 100%; margin: 8px 0; padding: 10px;
  background: {palette["primary"]}; color: #fff; border: none;
  border-radius: 6px; cursor: pointer; font-weight: bold; font-size: 14px;
  transition: transform 0.1s;
}}
.btn:hover {{ transform: scale(1.05); }}
</style>
</head>
<body>
<div class="game-container">
  <canvas id="board"></canvas>
  <div class="side-panel">
    <h2>TETRIS</h2>
    <div>Score</div><div class="stat" id="score">0</div>
    <div>Lines</div><div class="stat" id="lines">0</div>
    <div>Level</div><div class="stat" id="level">1</div>
    <div>Next</div>
    <canvas id="next" width="100" height="100"></canvas>
    <button class="btn" id="startBtn">START</button>
    <div class="controls">← → Move<br>↑ Rotate<br>↓ Soft Drop<br>Space Hard Drop<br>P Pause</div>
  </div>
</div>
<script>
const COLS=10, ROWS=20, BLOCK=30;
const boardCtx=document.getElementById('board').getContext('2d');
const nextCtx=document.getElementById('next').getContext('2d');
document.getElementById('board').width=COLS*BLOCK;
document.getElementById('board').height=ROWS*BLOCK;
const PIECES=[
  {{shape:[[1,1,1,1]],color:'#00f0f0'}},{{shape:[[1,1],[1,1]],color:'#f0f000'}},
  {{shape:[[0,1,0],[1,1,1]],color:'#a000f0'}},{{shape:[[1,1,0],[0,1,1]],color:'#00f000'}},
  {{shape:[[0,1,1],[1,1,0]],color:'#f00000'}},{{shape:[[1,0,0],[1,1,1]],color:'#0000f0'}},
  {{shape:[[0,0,1],[1,1,1]],color:'#f0a000'}}
];
let board=[],piece=null,nextPiece=null,px=0,py=0,score=0,lines=0,level=1;
let running=false,paused=false,dropInterval=800,lastDrop=0;

function createBoard(){{ return Array.from({{length:ROWS}},()=>Array(COLS).fill(null)); }}
function randPiece(){{ return {{...PIECES[Math.floor(Math.random()*PIECES.length)]}}; }}

function drawBlock(ctx,x,y,color,size){{ ctx.fillStyle=color; ctx.fillRect(x*size,y*size,size-1,size-1);
  ctx.fillStyle='rgba(255,255,255,0.2)'; ctx.fillRect(x*size,y*size,size,2); ctx.fillRect(x*size,y*size,2,size); }}

function drawBoard(){{
  boardCtx.fillStyle='{palette["background"]}'; boardCtx.fillRect(0,0,COLS*BLOCK,ROWS*BLOCK);
  for(let r=0;r<ROWS;r++) for(let c=0;c<COLS;c++) if(board[r][c]) drawBlock(boardCtx,c,r,board[r][c],BLOCK);
  if(piece) for(let r=0;r<piece.shape.length;r++) for(let c=0;c<piece.shape[r].length;c++)
    if(piece.shape[r][c]) drawBlock(boardCtx,px+c,py+r,piece.color,BLOCK);
}}

function drawNext(){{
  nextCtx.fillStyle='{palette["background"]}'; nextCtx.fillRect(0,0,100,100);
  if(!nextPiece) return;
  let s=nextPiece.shape, ox=(100-s[0].length*BLOCK/2)/2, oy=(100-s.length*BLOCK/2)/2;
  for(let r=0;r<s.length;r++) for(let c=0;c<s[r].length;c++)
    if(s[r][c]){{ nextCtx.fillStyle=nextPiece.color; nextCtx.fillRect(ox+c*BLOCK/2,oy+r*BLOCK/2,BLOCK/2-1,BLOCK/2-1); }}
}}

function collides(shape,x,y){{
  for(let r=0;r<shape.length;r++) for(let c=0;c<shape[r].length;c++)
    if(shape[r][c]){{ let nx=x+c, ny=y+r;
      if(nx<0||nx>=COLS||ny>=ROWS) return true;
      if(ny>=0&&board[ny][nx]) return true; }}
  return false;
}}

function lockPiece(){{
  for(let r=0;r<piece.shape.length;r++) for(let c=0;c<piece.shape[r].length;c++)
    if(piece.shape[r][c]&&py+r>=0) board[py+r][px+c]=piece.color;
  clearLines(); spawnPiece();
  if(collides(piece.shape,px,py)){{ gameOver(); }}
}}

function clearLines(){{
  let cleared=0;
  for(let r=ROWS-1;r>=0;r--)
    if(board[r].every(c=>c!==null)){{ board.splice(r,1); board.unshift(Array(COLS).fill(null)); cleared++; r++; }}
  if(cleared){{ let pts=[0,100,300,500,800]; score+=pts[cleared]*level; lines+=cleared;
    level=Math.floor(lines/10)+1; dropInterval=Math.max(50,800-(level-1)*70);
    document.getElementById('score').textContent=score; document.getElementById('lines').textContent=lines;
    document.getElementById('level').textContent=level; }}
}}

function spawnPiece(){{ piece=nextPiece||randPiece(); nextPiece=randPiece(); px=Math.floor((COLS-piece.shape[0].length)/2); py=-piece.shape.length;
  if(collides(piece.shape,px,py)) gameOver(); }}

function rotatePiece(){{
  let s=piece.shape, n=Array.from({{length:s[0].length}},()=>Array(s.length).fill(0));
  for(let r=0;r<s.length;r++) for(let c=0;c<s[r].length;c++) n[c][s.length-1-r]=s[r][c];
  if(!collides(n,px,py)) piece.shape=n;
}}

function hardDrop(){{ while(!collides(piece.shape,px,py+1)) py++; lockPiece(); }}

function gameOver(){{
  running=false;
  boardCtx.fillStyle='rgba(0,0,0,0.7)'; boardCtx.fillRect(0,0,COLS*BLOCK,ROWS*BLOCK);
  boardCtx.fillStyle='{palette["primary"]}'; boardCtx.font='24px monospace'; boardCtx.textAlign='center';
  boardCtx.fillText('GAME OVER',COLS*BLOCK/2,ROWS*BLOCK/2);
  boardCtx.fillStyle='{palette["text"]}'; boardCtx.font='14px monospace';
  boardCtx.fillText('Score: '+score,COLS*BLOCK/2,ROWS*BLOCK/2+30);
}}

function reset(){{ board=createBoard(); score=0; lines=0; level=1; dropInterval=800; running=true; paused=false;
  document.getElementById('score').textContent='0'; document.getElementById('lines').textContent='0';
  document.getElementById('level').textContent='1'; spawnPiece(); lastDrop=performance.now(); requestAnimationFrame(loop); }}

function loop(time){{
  if(!running) return;
  if(!paused){{
    if(time-lastDrop>dropInterval){{ if(!collides(piece.shape,px,py+1)) py++; else lockPiece(); lastDrop=time; }}
    drawBoard(); drawNext();
  }}
  requestAnimationFrame(loop);
}}

document.addEventListener('keydown',e=>{{
  if(!running){{ if(e.code==='Space'||e.code==='KeyS') reset(); return; }}
  if(e.code==='KeyP'){{ paused=!paused; return; }}
  if(paused) return;
  switch(e.code){{
    case 'ArrowLeft': if(!collides(piece.shape,px-1,py)) px--; break;
    case 'ArrowRight': if(!collides(piece.shape,px+1,py)) px++; break;
    case 'ArrowDown': if(!collides(piece.shape,px,py+1)) py++; lastDrop=performance.now(); break;
    case 'ArrowUp': rotatePiece(); break;
    case 'Space': hardDrop(); break;
  }}
  drawBoard();
}});
document.getElementById('startBtn').addEventListener('click',reset);
board=createBoard(); spawnPiece(); drawBoard(); drawNext();
boardCtx.fillStyle='{palette["text"]}'; boardCtx.font='16px monospace'; boardCtx.textAlign='center';
boardCtx.fillText('Press START or SPACE',COLS*BLOCK/2,ROWS*BLOCK/2);
</script>
</body>
</html>'''


# ═══════════════════════════════════════════════════════════════
# SNAKE
# ═══════════════════════════════════════════════════════════════

def _snake_template(spec, design, visuals) -> str:
    palette = visuals.get("color_palette", {
        "background": "#1a1a2e", "primary": "#16c79a", "secondary": "#0f3460",
        "accent": "#e94560", "text": "#eee", "grid": "#16213e"
    })
    gs = design.get("grid_size", {"width": 20, "height": 20})
    cw = design.get("canvas_size", {}).get("width", 400)
    ch = design.get("canvas_size", {}).get("height", 400)
    speed = design.get("speed", 150)

    return f'''<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Snake - 贪吃蛇</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{
  background: {palette["background"]};
  display: flex; justify-content: center; align-items: center;
  height: 100vh; font-family: 'Courier New', monospace;
}}
.game-wrapper {{ text-align: center; }}
.header {{ display: flex; justify-content: space-between; align-items: center;
  padding: 10px 20px; background: {palette["grid"]}; border-radius: 10px 10px 0 0;
  color: {palette["text"]}; }}
.header h1 {{ color: {palette["primary"]}; font-size: 24px; }}
.score-display {{ font-size: 28px; color: {palette["accent"]}; font-weight: bold; }}
#canvas {{ border: 3px solid {palette["primary"]}; border-radius: 0 0 10px 10px;
  background: {palette["grid"]}; }}
.controls {{ padding: 10px; display: flex; gap: 10px; justify-content: center; }}
.btn {{
  padding: 10px 24px; background: {palette["primary"]}; color: #fff;
  border: none; border-radius: 6px; cursor: pointer; font-weight: bold; font-size: 14px;
  transition: transform 0.1s;
}}
.btn:hover {{ transform: scale(1.05); }}
.hint {{ color: {palette["text"]}; opacity: 0.6; font-size: 12px; margin-top: 8px; }}
</style>
</head>
<body>
<div class="game-wrapper">
  <div class="header">
    <h1>SNAKE</h1>
    <div>Score: <span class="score-display" id="score">0</span></div>
    <div>Best: <span class="score-display" id="best">0</span></div>
  </div>
  <canvas id="canvas"></canvas>
  <div class="controls">
    <button class="btn" id="startBtn">START</button>
  </div>
  <div class="hint">Arrow Keys / WASD to move | P to pause</div>
</div>
<script>
const GRID={gs.get("width", 20)},CELL={int(cw / gs.get("width", 20))};
const canvas=document.getElementById('canvas');
canvas.width=GRID*CELL; canvas.height=GRID*CELL;
const ctx=canvas.getContext('2d');
let snake=[{{x:Math.floor(GRID/2),y:Math.floor(GRID/2)}}];
let dir={{x:1,y:0}},food=null,snakeLen=3;
let score=0,best=parseInt(localStorage.getItem('snakeBest')||'0');
let running=false,paused=false,lastMove=0;

document.getElementById('best').textContent=best;

function spawnFood(){{
  do{{ food={{x:Math.floor(Math.random()*GRID),y:Math.floor(Math.random()*GRID)}};
  }}while(snake.some(s=>s.x===food.x&&s.y===food.y));
}}

function reset(){{
  snake=[{{x:Math.floor(GRID/2),y:Math.floor(GRID/2)}}]; dir={{x:1,y:0}};
  snakeLen=3; score=0; running=true; paused=false; lastMove=0;
  document.getElementById('score').textContent='0'; spawnFood();
  requestAnimationFrame(loop);
}}

function gameOver(){{
  running=false;
  if(score>best){{ best=score; localStorage.setItem('snakeBest',best); document.getElementById('best').textContent=best; }}
  ctx.fillStyle='rgba(0,0,0,0.7)'; ctx.fillRect(0,0,canvas.width,canvas.height);
  ctx.fillStyle='{palette["primary"]}'; ctx.font='24px monospace'; ctx.textAlign='center';
  ctx.fillText('GAME OVER',canvas.width/2,canvas.height/2);
  ctx.fillStyle='{palette["text"]}'; ctx.font='14px monospace';
  ctx.fillText('Score: '+score,canvas.width/2,canvas.height/2+30);
}}

function draw(){{
  ctx.fillStyle='{palette["grid"]}'; ctx.fillRect(0,0,canvas.width,canvas.height);
  for(let i=0;i<snake.length;i++){{
    let s=snake[i], alpha=1-(i/snake.length)*0.5;
    ctx.fillStyle=i===0?'{palette["primary"]}':`rgba({int(palette["secondary"][1:3],16)},{int(palette["secondary"][3:5],16)},{int(palette["secondary"][5:7],16)},${{alpha}})`;
    ctx.fillRect(s.x*CELL+1,s.y*CELL+1,CELL-2,CELL-2);
  }}
  ctx.fillStyle='{palette["accent"]}'; ctx.beginPath();
  ctx.arc(food.x*CELL+CELL/2,food.y*CELL+CELL/2,CELL/2-2,0,Math.PI*2); ctx.fill();
  if(!running&&snake.length===1){{
    ctx.fillStyle='{palette["text"]}'; ctx.font='16px monospace'; ctx.textAlign='center';
    ctx.fillText('Press START or SPACE',canvas.width/2,canvas.height/2);
  }}
}}

function loop(time){{
  if(!running) return;
  if(!paused&&time-lastMove>{speed}){{
    let head=snake[snake.length-1], nx=head.x+dir.x, ny=head.y+dir.y;
    if(nx<0||nx>=GRID||ny<0||ny>=GRID||snake.some(s=>s.x===nx&&s.y===ny)){{ gameOver(); draw(); return; }}
    snake.push({{x:nx,y:ny}});
    if(nx===food.x&&ny===food.y){{ score+=10; snakeLen++; document.getElementById('score').textContent=score; spawnFood(); }}
    while(snake.length>snakeLen) snake.shift();
    lastMove=time;
  }}
  draw(); requestAnimationFrame(loop);
}}

document.addEventListener('keydown',e=>{{
  if(e.code==='Space'||e.code==='KeyS'){{ if(!running) reset(); return; }}
  if(e.code==='KeyP'){{ paused=!paused; return; }}
  if(!running||paused) return;
  let nd=null;
  switch(e.code){{ case 'ArrowUp':case 'KeyW': nd={{x:0,y:-1}}; break;
    case 'ArrowDown':case 'KeyS': nd={{x:0,y:1}}; break;
    case 'ArrowLeft':case 'KeyA': nd={{x:-1,y:0}}; break;
    case 'ArrowRight':case 'KeyD': nd={{x:1,y:0}}; break; }}
  if(nd&&!(nd.x===-dir.x&&nd.y===-dir.y)) dir=nd;
}});
document.getElementById('startBtn').addEventListener('click',reset);
draw();
</script>
</body>
</html>'''


# ═══════════════════════════════════════════════════════════════
# MAZE
# ═══════════════════════════════════════════════════════════════

def _maze_template(spec, design, visuals) -> str:
    palette = visuals.get("color_palette", {
        "background": "#1a1a2e", "primary": "#f9a826", "secondary": "#0f3460",
        "accent": "#16c79a", "text": "#eee", "grid": "#16213e"
    })
    cw = design.get("canvas_size", {}).get("width", 500)
    ch = design.get("canvas_size", {}).get("height", 500)
    mw, mh = 21, 21

    return f'''<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Maze - 迷宫</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{
  background: {palette["background"]};
  display: flex; justify-content: center; align-items: center;
  height: 100vh; font-family: 'Courier New', monospace;
}}
.game-wrapper {{ text-align: center; }}
.header {{
  display: flex; justify-content: space-between; padding: 10px 20px;
  background: {palette["grid"]}; border-radius: 10px 10px 0 0; color: {palette["text"]};
}}
.header h1 {{ color: {palette["primary"]}; font-size: 22px; }}
.header span {{ font-size: 20px; color: {palette["accent"]}; }}
#canvas {{ border: 3px solid {palette["primary"]}; border-radius: 0 0 10px 10px; }}
.controls {{ padding: 10px; display: flex; gap: 10px; justify-content: center; }}
.btn {{
  padding: 10px 20px; background: {palette["primary"]}; color: #fff;
  border: none; border-radius: 6px; cursor: pointer; font-weight: bold; font-size: 14px;
}}
.btn:hover {{ transform: scale(1.05); }}
.btn-sm {{ padding: 6px 14px; font-size: 12px; background: {palette["secondary"]}; }}
.hint {{ color: {palette["text"]}; opacity: 0.6; font-size: 12px; margin-top: 6px; }}
</style>
</head>
<body>
<div class="game-wrapper">
  <div class="header">
    <h1>MAZE RUNNER</h1>
    <span>Time: <span id="timer">0</span>s</span>
    <span>Steps: <span id="steps">0</span></span>
  </div>
  <canvas id="canvas"></canvas>
  <div class="controls">
    <button class="btn btn-sm" onclick="newMaze(15)">Small</button>
    <button class="btn btn-sm" onclick="newMaze(21)">Medium</button>
    <button class="btn btn-sm" onclick="newMaze(31)">Large</button>
    <button class="btn" id="resetBtn">RESET</button>
  </div>
  <div class="hint">Arrow Keys / WASD to move | Reach the green goal!</div>
</div>
<script>
let MAZE_W=21,MAZE_H=21;
const canvas=document.getElementById('canvas'),ctx=canvas.getContext('2d');
let maze=[],px=1,py=1,gx=0,gy=0,steps=0,startTime=0,timerId=null;
let running=true;

function initCanvas(){{
  let cs=Math.floor(Math.min(500,window.innerWidth-40)/MAZE_W);
  canvas.width=MAZE_W*cs; canvas.height=MAZE_H*cs;
}}

function generateMaze(w,h){{
  let m=Array.from({{length:h}},()=>Array(w).fill(1));
  function carve(x,y){{
    m[y][x]=0;
    let dirs=[[0,-2],[2,0],[0,2],[-2,0]].sort(()=>Math.random()-0.5);
    for(let [dx,dy] of dirs){{
      let nx=x+dx, ny=y+dy;
      if(nx>0&&nx<w-1&&ny>0&&ny<h-1&&m[ny][nx]===1){{
        m[y+dy/2][x+dx/2]=0; carve(nx,ny);
      }}
    }}
  }}
  carve(1,1);
  gx=w-2; gy=h-2; m[gy][gx]=0;
  return m;
}}

function drawMaze(){{
  let cs=Math.floor(canvas.width/MAZE_W);
  ctx.fillStyle='{palette["grid"]}'; ctx.fillRect(0,0,canvas.width,canvas.height);
  for(let y=0;y<MAZE_H;y++) for(let x=0;x<MAZE_W;x++){{
    if(maze[y][x]===1){{ ctx.fillStyle='{palette["secondary"]}'; ctx.fillRect(x*cs,y*cs,cs,cs); }}
  }}
  ctx.fillStyle='{palette["accent"]}'; ctx.fillRect(gx*cs+2,gy*cs+2,cs-4,cs-4);
  ctx.fillStyle='{palette["primary"]}'; ctx.fillRect(px*cs+2,py*cs+2,cs-4,cs-4);
  ctx.fillStyle='rgba(255,255,255,0.3)'; ctx.fillRect(px*cs,py*cs,cs,2); ctx.fillRect(px*cs,py*cs,2,cs);
}}

function move(dx,dy){{
  if(!running) return;
  let nx=px+dx, ny=py+dy;
  if(nx>=0&&nx<MAZE_W&&ny>=0&&ny<MAZE_H&&maze[ny][nx]===0){{
    px=nx; py=ny; steps++; document.getElementById('steps').textContent=steps;
    if(px===gx&&py===gy) win();
    drawMaze();
  }}
}}

function win(){{
  running=false; clearInterval(timerId);
  ctx.fillStyle='rgba(0,0,0,0.7)'; ctx.fillRect(0,0,canvas.width,canvas.height);
  ctx.fillStyle='{palette["accent"]}'; ctx.font='24px monospace'; ctx.textAlign='center';
  ctx.fillText('ESCAPED!',canvas.width/2,canvas.height/2-10);
  ctx.fillStyle='{palette["text"]}'; ctx.font='14px monospace';
  let t=Math.floor((Date.now()-startTime)/1000);
  ctx.fillText(`${{t}}s | ${{steps}} steps`,canvas.width/2,canvas.height/2+20);
}}

function newMaze(size){{
  MAZE_W=size; MAZE_H=size; px=1; py=1; steps=0; running=true;
  clearInterval(timerId); startTime=Date.now();
  document.getElementById('steps').textContent='0'; document.getElementById('timer').textContent='0';
  timerId=setInterval(()=>{{ if(running) document.getElementById('timer').textContent=Math.floor((Date.now()-startTime)/1000); }},200);
  initCanvas(); maze=generateMaze(MAZE_W,MAZE_H); drawMaze();
}}

document.addEventListener('keydown',e=>{{
  switch(e.code){{
    case 'ArrowUp':case 'KeyW': move(0,-1); break;
    case 'ArrowDown':case 'KeyS': move(0,1); break;
    case 'ArrowLeft':case 'KeyA': move(-1,0); break;
    case 'ArrowRight':case 'KeyD': move(1,0); break;
  }}
}});
document.getElementById('resetBtn').addEventListener('click',()=>newMaze(MAZE_W));
newMaze(21);
</script>
</body>
</html>'''


# ═══════════════════════════════════════════════════════════════
# SOKOBAN
# ═══════════════════════════════════════════════════════════════

def _sokoban_template(spec, design, visuals) -> str:
    palette = visuals.get("color_palette", {
        "background": "#1a1a2e", "primary": "#f39c12", "secondary": "#8e44ad",
        "accent": "#2ecc71", "text": "#eee", "grid": "#16213e"
    })
    cw = design.get("canvas_size", {}).get("width", 400)
    ch = design.get("canvas_size", {}).get("height", 400)

    return f'''<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Sokoban - 推箱子</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{
  background: {palette["background"]};
  display: flex; justify-content: center; align-items: center;
  height: 100vh; font-family: 'Courier New', monospace;
}}
.game-wrapper {{ text-align: center; }}
.header {{
  display: flex; justify-content: space-between; padding: 10px 20px;
  background: {palette["grid"]}; border-radius: 10px 10px 0 0; color: {palette["text"]};
}}
.header h1 {{ color: {palette["primary"]}; font-size: 22px; }}
.header span {{ font-size: 18px; color: {palette["accent"]}; }}
#canvas {{ border: 3px solid {palette["primary"]}; border-radius: 0 0 10px 10px; }}
.controls {{ padding: 10px; display: flex; gap: 10px; justify-content: center; }}
.btn {{
  padding: 10px 20px; background: {palette["primary"]}; color: #fff;
  border: none; border-radius: 6px; cursor: pointer; font-weight: bold; font-size: 14px;
}}
.btn:hover {{ transform: scale(1.05); }}
.hint {{ color: {palette["text"]}; opacity: 0.6; font-size: 12px; margin-top: 6px; }}
</style>
</head>
<body>
<div class="game-wrapper">
  <div class="header">
    <h1>SOKOBAN</h1>
    <span>Moves: <span id="moves">0</span></span>
    <span>Level: <span id="lvl">1</span>/5</span>
  </div>
  <canvas id="canvas"></canvas>
  <div class="controls">
    <button class="btn" id="undoBtn">UNDO</button>
    <button class="btn" id="resetBtn">RESET</button>
  </div>
  <div class="hint">Arrow Keys / WASD to push boxes onto targets!</div>
</div>
<script>
const LEVELS=[
  {{ map:["  ####  ","###  ###","#  $  @#","#  #$  #","## .$ ##"," # . .# "," # .$ # "," ## ### ","  ###  "],
   w:9,h:9 }},
  {{ map:["########","#  #   #","# $@$  #","# .$.# #","# .  $ #","#  ##  #","# .  # #","#      #","########"],
   w:8,h:9 }},
  {{ map:["  ######  ","  #    #  ","###$#$ ###","#   # .  #","# $   $ #","## #.# ##"," # . .#  "," #  @ #  "," #  ###  ","  ####   "],
   w:10,h:10 }},
  {{ map:["########","#  @   #","# $  $ #","#.###$ #","#  . . #","#  #   #","# .  . #","#   $  #","########"],
   w:8,h:9 }},
  {{ map:["  ######","###    #","#  .#$ #","#   #  #","## $.$ #"," # . $##"," #  @ # "," ### #  ","   ###  "],
   w:8,h:9 }},
];

let level=0,map=[],h=0,w=0,cs=0,moves=0,history=[];
let player={{x:0,y:0}}, boxes=[], targets=[];
const canvas=document.getElementById('canvas'),ctx=canvas.getContext('2d');

function loadLevel(idx){{
  let l=LEVELS[idx]; w=l.w; h=l.map.length; cs=Math.floor(400/w);
  canvas.width=w*cs; canvas.height=h*cs;
  map=l.map.map(r=>r.padEnd(w,' ').split('')); boxes=[]; targets=[]; history=[]; moves=0;
  document.getElementById('moves').textContent='0'; document.getElementById('lvl').textContent=idx+1;
  for(let y=0;y<h;y++) for(let x=0;x<w;x++){{
    let c=map[y][x];
    if(c==='@'){{ player={{x,y}}; map[y][x]=' '; }}
    else if(c==='$'){{ boxes.push({{x,y}}); map[y][x]=' '; }}
    else if(c==='.'){{ targets.push({{x,y}}); }}
    else if(c==='*'){{ boxes.push({{x,y}}); targets.push({{x,y}}); map[y][x]='.'; }}
  }}
}}

function draw(){{
  ctx.fillStyle='{palette["grid"]}'; ctx.fillRect(0,0,canvas.width,canvas.height);
  for(let y=0;y<h;y++) for(let x=0;x<w;x++){{
    if(map[y][x]==='#'){{ ctx.fillStyle='{palette["secondary"]}'; ctx.fillRect(x*cs,y*cs,cs,cs); }}
    else if(map[y][x]==='.'){{ ctx.fillStyle='rgba({int(palette["accent"][1:3],16)},{int(palette["accent"][3:5],16)},{int(palette["accent"][5:7],16)},0.3)'; ctx.beginPath(); ctx.arc(x*cs+cs/2,y*cs+cs/2,cs/4,0,Math.PI*2); ctx.fill(); }}
  }}
  targets.forEach(t=>{{ ctx.fillStyle='rgba({int(palette["accent"][1:3],16)},{int(palette["accent"][3:5],16)},{int(palette["accent"][5:7],16)},0.4)'; ctx.beginPath(); ctx.arc(t.x*cs+cs/2,t.y*cs+cs/2,cs/4,0,Math.PI*2); ctx.fill(); }});
  boxes.forEach(b=>{{
    let onTarget=targets.some(t=>t.x===b.x&&t.y===b.y);
    ctx.fillStyle=onTarget?'{palette["accent"]}':'{palette["primary"]}'; ctx.fillRect(b.x*cs+2,b.y*cs+2,cs-4,cs-4);
  }});
  ctx.fillStyle='#fff'; ctx.fillRect(player.x*cs+4,player.y*cs+4,cs-8,cs-8);
  ctx.fillStyle='rgba(255,255,255,0.4)'; ctx.fillRect(player.x*cs+4,player.y*cs+4,cs-8,3);
}}

function isBox(x,y){{ return boxes.findIndex(b=>b.x===x&&b.y===y); }}
function isWall(x,y){{ if(x<0||x>=w||y<0||y>=h) return true; return map[y][x]==='#'; }}

function move(dx,dy){{
  let nx=player.x+dx, ny=player.y+dy;
  if(isWall(nx,ny)) return;
  let bi=isBox(nx,ny);
  if(bi>=0){{
    let bx=nx+dx, by=ny+dy;
    if(isWall(bx,by)||isBox(bx,by)>=0) return;
    history.push({{p:{{...player}},b:[...boxes.map(b=>({{...b}}))],m:moves}});
    boxes[bi]={{x:bx,y:by}};
  }}else{{ history.push({{p:{{...player}},b:[...boxes.map(b=>({{...b}}))],m:moves}}); }}
  player.x=nx; player.y=ny; moves++;
  document.getElementById('moves').textContent=moves;
  draw();
  if(boxes.every(b=>targets.some(t=>t.x===b.x&&t.y===b.y))){{
    setTimeout(()=>{{
      if(level<LEVELS.length-1){{ level++; loadLevel(level); draw(); }}
      else{{ ctx.fillStyle='rgba(0,0,0,0.7)'; ctx.fillRect(0,0,canvas.width,canvas.height);
        ctx.fillStyle='{palette["accent"]}'; ctx.font='20px monospace'; ctx.textAlign='center';
        ctx.fillText('ALL CLEAR!',canvas.width/2,canvas.height/2); }}
    }},300);
  }}
}}

function undo(){{
  if(history.length===0) return;
  let s=history.pop(); player=s.p; boxes=s.b; moves=s.m;
  document.getElementById('moves').textContent=moves; draw();
}}

document.addEventListener('keydown',e=>{{
  switch(e.code){{
    case 'ArrowUp':case 'KeyW': move(0,-1); break;
    case 'ArrowDown':case 'KeyS': move(0,1); break;
    case 'ArrowLeft':case 'KeyA': move(-1,0); break;
    case 'ArrowRight':case 'KeyD': move(1,0); break;
    case 'KeyZ': undo(); break;
  }}
}});
document.getElementById('undoBtn').addEventListener('click',undo);
document.getElementById('resetBtn').addEventListener('click',()=>{{ loadLevel(level); draw(); }});
loadLevel(0); draw();
</script>
</body>
</html>'''


# ═══════════════════════════════════════════════════════════════
# DINO RUNNER
# ═══════════════════════════════════════════════════════════════

def _dino_template(spec, design, visuals) -> str:
    palette = visuals.get("color_palette", {
        "background": "#f7f7f7", "primary": "#535353", "secondary": "#535353",
        "accent": "#e74c3c", "text": "#535353", "grid": "#ddd"
    })

    return f'''<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Dino Runner - 恐龙跑酷</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{
  background: {palette["background"]};
  display: flex; justify-content: center; align-items: center;
  height: 100vh; font-family: 'Courier New', monospace;
}}
.game-wrapper {{ text-align: center; }}
.header {{
  display: flex; justify-content: space-between; padding: 10px 20px;
  background: #fff; border: 2px solid {palette["grid"]}; border-radius: 10px 10px 0 0;
}}
.header h1 {{ color: {palette["primary"]}; font-size: 22px; }}
.header span {{ font-size: 24px; color: {palette["accent"]}; font-weight: bold; }}
#canvas {{ border: 2px solid {palette["grid"]}; border-radius: 0 0 10px 10px; background: #fff; }}
.controls {{ padding: 10px; }}
.btn {{
  padding: 10px 24px; background: {palette["primary"]}; color: #fff;
  border: none; border-radius: 6px; cursor: pointer; font-weight: bold; font-size: 14px;
}}
.btn:hover {{ transform: scale(1.05); }}
.hint {{ color: {palette["text"]}; opacity: 0.6; font-size: 12px; margin-top: 6px; }}
</style>
</head>
<body>
<div class="game-wrapper">
  <div class="header">
    <h1>DINO RUNNER</h1>
    <span id="score">0</span>
  </div>
  <canvas id="canvas" width="700" height="250"></canvas>
  <div class="controls"><button class="btn" id="startBtn">START</button></div>
  <div class="hint">SPACE / ↑ to Jump | ↓ to Duck</div>
</div>
<script>
const canvas=document.getElementById('canvas'),ctx=canvas.getContext('2d');
const GROUND=210;

let dino={{x:60,y:GROUND,w:30,h:45,vy:0,jumping:false,ducking:false}};
let obstacles=[],score=0,best=parseInt(localStorage.getItem('dinoBest')||'0');
let running=false,gameSpd=6,frameCount=0;
const GRAVITY=0.8, JUMP_FORCE=-14;

function drawDino(){{
  ctx.fillStyle='{palette["primary"]}';
  if(dino.ducking){{
    ctx.fillRect(dino.x,dino.y+20,dino.w+10,dino.h-20);
    ctx.fillRect(dino.x+20,dino.y+10,15,10);
  }}else{{
    ctx.fillRect(dino.x,dino.y,dino.w,dino.h);
    ctx.fillRect(dino.x+20,dino.y-15,12,15);
    let legOffset=Math.sin(frameCount*0.3)*5;
    ctx.fillRect(dino.x+5,dino.y+dino.h,dino.w/3,8+legOffset);
    ctx.fillRect(dino.x+dino.w-12,dino.y+dino.h,dino.w/3,8-legOffset);
    ctx.fillStyle='#fff'; ctx.fillRect(dino.x+22,dino.y-12,4,5);
  }}
}}

function drawObstacles(){{
  obstacles.forEach(o=>{{
    if(o.type==='cactus'){{
      ctx.fillStyle='{palette["secondary"]}';
      ctx.fillRect(o.x,GROUND-30,14,30); ctx.fillRect(o.x-3,GROUND-20,20,8);
    }}else{{
      ctx.fillStyle='{palette["accent"]}'; ctx.fillRect(o.x,GROUND-45-o.yOff,20,14);
    }}
  }});
}}

function drawGround(){{
  ctx.strokeStyle='{palette["grid"]}'; ctx.lineWidth=2; ctx.beginPath();
  ctx.moveTo(0,GROUND); ctx.lineTo(canvas.width,GROUND); ctx.stroke();
  for(let i=0;i<canvas.width;i+=20){{
    let offset=(frameCount*3)%20;
    ctx.fillStyle='{palette["grid"]}'; ctx.fillRect(i-offset,GROUND+5,10,2);
  }}
}}

function update(){{
  if(!running) return;
  frameCount++;
  if(dino.jumping){{
    dino.vy+=GRAVITY; dino.y+=dino.vy;
    if(dino.y>=GROUND){{ dino.y=GROUND; dino.vy=0; dino.jumping=false; }}
  }}
  obstacles=obstacles.filter(o=>o.x>-30);
  obstacles.forEach(o=>o.x-=gameSpd);
  if(frameCount%Math.max(40,120-Math.floor(score/100)*5)===0){{
    let types=['cactus','cactus','cactus','bird'];
    let t=types[Math.floor(Math.random()*types.length)];
    obstacles.push({{x:canvas.width,type:t,yOff:t==='bird'?(Math.random()>0.5?15:0):0}});
  }}
  for(let o of obstacles){{
    let bx=dino.ducking?dino.y+20:dino.y, bw=dino.ducking?dino.w+10:dino.w;
    let bh=dino.ducking?dino.h-20:dino.h;
    let ox=o.x, oy=o.type==='bird'?GROUND-45-o.yOff:GROUND-30, ow=o.type==='bird'?20:14, oh=o.type==='bird'?14:30;
    if(dino.x<ox+ow&&dino.x+bw>ox&&bx<oy+oh&&bx+bh>oy){{ gameOver(); return; }}
  }}
  score++; document.getElementById('score').textContent=score;
  gameSpd=6+Math.floor(score/200)*0.5;
}}

function draw(){{
  ctx.clearRect(0,0,canvas.width,canvas.height);
  drawGround(); drawObstacles(); drawDino();
}}

function gameOver(){{
  running=false;
  if(score>best){{ best=score; localStorage.setItem('dinoBest',best); }}
  ctx.fillStyle='rgba(0,0,0,0.6)'; ctx.fillRect(0,0,canvas.width,canvas.height);
  ctx.fillStyle='{palette["accent"]}'; ctx.font='24px monospace'; ctx.textAlign='center';
  ctx.fillText('GAME OVER',canvas.width/2,canvas.height/2-10);
  ctx.fillStyle='{palette["text"]}'; ctx.font='14px monospace';
  ctx.fillText('Score: '+score+' | Best: '+best,canvas.width/2,canvas.height/2+20);
}}

function reset(){{
  dino={{x:60,y:GROUND,w:30,h:45,vy:0,jumping:false,ducking:false}};
  obstacles=[]; score=0; gameSpd=6; frameCount=0; running=true;
  document.getElementById('score').textContent='0';
  requestAnimationFrame(loop);
}}

function loop(){{
  update(); draw(); requestAnimationFrame(loop);
}}

document.addEventListener('keydown',e=>{{
  if(e.code==='Space'||e.code==='ArrowUp'){{
    e.preventDefault();
    if(!running){{ reset(); return; }}
    if(!dino.jumping){{ dino.vy=JUMP_FORCE; dino.jumping=true; }}
  }}
  if(e.code==='ArrowDown'){{ dino.ducking=true; }}
}});
document.addEventListener('keyup',e=>{{
  if(e.code==='ArrowDown'){{ dino.ducking=false; }}
}});
document.getElementById('startBtn').addEventListener('click',reset);
draw();
ctx.fillStyle='{palette["text"]}'; ctx.font='16px monospace'; ctx.textAlign='center';
ctx.fillText('Press START or SPACE',canvas.width/2,canvas.height/2);
</script>
</body>
</html>'''


# ═══════════════════════════════════════════════════════════════
# BREAKOUT
# ═══════════════════════════════════════════════════════════════

def _breakout_template(spec, design, visuals) -> str:
    palette = visuals.get("color_palette", {
        "background": "#1a1a2e", "primary": "#e94560", "secondary": "#0f3460",
        "accent": "#f9a826", "text": "#eee", "grid": "#16213e"
    })

    return f'''<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Breakout - 打砖块</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{
  background: {palette["background"]};
  display: flex; justify-content: center; align-items: center;
  height: 100vh; font-family: 'Courier New', monospace;
}}
.game-wrapper {{ text-align: center; }}
.header {{
  display: flex; justify-content: space-between; padding: 10px 20px;
  background: {palette["grid"]}; border-radius: 10px 10px 0 0; color: {palette["text"]};
}}
.header h1 {{ color: {palette["primary"]}; font-size: 22px; }}
.header span {{ font-size: 20px; color: {palette["accent"]}; }}
#canvas {{ border: 3px solid {palette["primary"]}; border-radius: 0 0 10px 10px; background: {palette["grid"]}; }}
.controls {{ padding: 10px; }}
.btn {{
  padding: 10px 24px; background: {palette["primary"]}; color: #fff;
  border: none; border-radius: 6px; cursor: pointer; font-weight: bold; font-size: 14px;
}}
.btn:hover {{ transform: scale(1.05); }}
.hint {{ color: {palette["text"]}; opacity: 0.6; font-size: 12px; margin-top: 6px; }}
</style>
</head>
<body>
<div class="game-wrapper">
  <div class="header">
    <h1>BREAKOUT</h1>
    <span>Score: <span id="score">0</span></span>
    <span>Lives: <span id="lives">3</span></span>
    <span>Level: <span id="lvl">1</span></span>
  </div>
  <canvas id="canvas" width="500" height="500"></canvas>
  <div class="controls"><button class="btn" id="startBtn">START</button></div>
  <div class="hint">Mouse / ← → to move | SPACE to launch ball</div>
</div>
<script>
const canvas=document.getElementById('canvas'),ctx=canvas.getContext('2d');
const ROWS=6,COLS=10;

let paddle={{x:200,y:470,w:80,h:12}};
let ball={{x:250,y:450,r:6,vx:3,vy:-3,stuck:true}};
let bricks=[],score=0,lives=3,level=1,running=false;

function initBricks(){{
  bricks=[];
  let colors=['{palette["primary"]}','{palette["accent"]}','#e74c3c','#3498db','#2ecc71','#9b59b6'];
  for(let r=0;r<ROWS;r++) for(let c=0;c<COLS;c++)
    bricks.push({{x:c*48+10,y:r*20+40,w:44,h:16,color:colors[r],alive:true}});
  ball.stuck=true; ball.x=paddle.x+paddle.w/2; ball.y=paddle.y-ball.r;
}}

function draw(){{
  ctx.fillStyle='{palette["grid"]}'; ctx.fillRect(0,0,canvas.width,canvas.height);
  ctx.fillStyle='{palette["primary"]}'; ctx.fillRect(paddle.x,paddle.y,paddle.w,paddle.h);
  ctx.fillStyle='#fff'; ctx.beginPath(); ctx.arc(ball.x,ball.y,ball.r,0,Math.PI*2); ctx.fill();
  bricks.filter(b=>b.alive).forEach(b=>{{ ctx.fillStyle=b.color; ctx.fillRect(b.x,b.y,b.w,b.h); }});
  if(ball.stuck&&running){{
    ctx.fillStyle='{palette["text"]}'; ctx.font='14px monospace'; ctx.textAlign='center';
    ctx.fillText('Press SPACE to launch',canvas.width/2,canvas.height/2+60);
  }}
}}

function update(){{
  if(!running||ball.stuck) return;
  ball.x+=ball.vx; ball.y+=ball.vy;
  if(ball.x-ball.r<=0||ball.x+ball.r>=canvas.width) ball.vx*=-1;
  if(ball.y-ball.r<=0) ball.vy*=-1;
  if(ball.y+ball.r>=canvas.height){{ lives--; document.getElementById('lives').textContent=lives;
    if(lives<=0){{ gameOver(); return; }}
    ball.stuck=true; ball.x=paddle.x+paddle.w/2; ball.y=paddle.y-ball.r; ball.vx=3; ball.vy=-3;
  }}
  if(ball.y+ball.r>=paddle.y&&ball.y-ball.r<=paddle.y+paddle.h&&ball.x>=paddle.x&&ball.x<=paddle.x+paddle.w){{
    ball.vy=-Math.abs(ball.vy);
    ball.vx+=(ball.x-paddle.x-paddle.w/2)*0.15;
    if(Math.abs(ball.vx)>8) ball.vx=ball.vx>0?8:-8;
    ball.y=paddle.y-ball.r;
  }}
  for(let b of bricks){{
    if(!b.alive) continue;
    if(ball.x+ball.r>b.x&&ball.x-ball.r<b.x+b.w&&ball.y+ball.r>b.y&&ball.y-ball.r<b.y+b.h){{
      b.alive=false; ball.vy*=-1; score+=10;
      document.getElementById('score').textContent=score;
      if(bricks.every(b=>!b.alive)) nextLevel();
      break;
    }}
  }}
}}

function nextLevel(){{
  level++; document.getElementById('lvl').textContent=level;
  ball.stuck=true; ball.x=paddle.x+paddle.w/2; ball.y=paddle.y-ball.r;
  ball.vx=3+level; ball.vy=-(3+level); initBricks();
}}

function gameOver(){{
  running=false;
  ctx.fillStyle='rgba(0,0,0,0.7)'; ctx.fillRect(0,0,canvas.width,canvas.height);
  ctx.fillStyle='{palette["primary"]}'; ctx.font='24px monospace'; ctx.textAlign='center';
  ctx.fillText('GAME OVER',canvas.width/2,canvas.height/2);
  ctx.fillStyle='{palette["text"]}'; ctx.font='14px monospace';
  ctx.fillText('Score: '+score,canvas.width/2,canvas.height/2+25);
}}

function reset(){{
  score=0; lives=3; level=1; paddle.x=200;
  document.getElementById('score').textContent='0'; document.getElementById('lives').textContent='3';
  document.getElementById('lvl').textContent='1';
  ball={{x:paddle.x+paddle.w/2,y:paddle.y-10,r:6,vx:3,vy:-3,stuck:true}};
  running=true; initBricks(); requestAnimationFrame(loop);
}}

function loop(){{ update(); draw(); requestAnimationFrame(loop); }}

canvas.addEventListener('mousemove',e=>{{
  let rect=canvas.getBoundingClientRect(), mx=e.clientX-rect.left;
  paddle.x=Math.max(0,Math.min(canvas.width-paddle.w,mx-paddle.w/2));
  if(ball.stuck) ball.x=paddle.x+paddle.w/2;
}});
document.addEventListener('keydown',e=>{{
  if(e.code==='Space'){{ if(ball.stuck&&running) ball.stuck=false; else if(!running) reset(); }}
  if(e.code==='ArrowLeft') paddle.x=Math.max(0,paddle.x-20);
  if(e.code==='ArrowRight') paddle.x=Math.min(canvas.width-paddle.w,paddle.x+20);
  if(ball.stuck) ball.x=paddle.x+paddle.w/2;
}});
document.getElementById('startBtn').addEventListener('click',reset);
initBricks(); draw();
ctx.fillStyle='{palette["text"]}'; ctx.font='16px monospace'; ctx.textAlign='center';
ctx.fillText('Press START or SPACE',canvas.width/2,canvas.height/2+40);
</script>
</body>
</html>'''


# ═══════════════════════════════════════════════════════════════
# PONG
# ═══════════════════════════════════════════════════════════════

def _pong_template(spec, design, visuals) -> str:
    palette = visuals.get("color_palette", {
        "background": "#1a1a2e", "primary": "#16c79a", "secondary": "#e94560",
        "accent": "#f9a826", "text": "#eee", "grid": "#16213e"
    })

    return f'''<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Pong - 乒乓球</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{
  background: {palette["background"]};
  display: flex; justify-content: center; align-items: center;
  height: 100vh; font-family: 'Courier New', monospace;
}}
.game-wrapper {{ text-align: center; }}
.header {{
  display: flex; justify-content: space-between; padding: 10px 20px;
  background: {palette["grid"]}; border-radius: 10px 10px 0 0; color: {palette["text"]};
}}
.header h1 {{ color: {palette["primary"]}; font-size: 22px; }}
.header span {{ font-size: 22px; color: {palette["accent"]}; font-weight: bold; }}
#canvas {{ border: 3px solid {palette["primary"]}; border-radius: 0 0 10px 10px;
  background: {palette["grid"]}; }}
.controls {{ padding: 10px; }}
.btn {{
  padding: 10px 24px; background: {palette["primary"]}; color: #fff;
  border: none; border-radius: 6px; cursor: pointer; font-weight: bold; font-size: 14px; margin: 0 5px;
}}
.btn:hover {{ transform: scale(1.05); }}
.hint {{ color: {palette["text"]}; opacity: 0.6; font-size: 12px; margin-top: 6px; }}
</style>
</head>
<body>
<div class="game-wrapper">
  <div class="header">
    <h1>PONG</h1>
    <span><span id="scoreL">0</span> - <span id="scoreR">0</span></span>
  </div>
  <canvas id="canvas" width="600" height="400"></canvas>
  <div class="controls">
    <button class="btn" onclick="startGame(1)">1 Player</button>
    <button class="btn" onclick="startGame(2)">2 Players</button>
  </div>
  <div class="hint">Player 1: W/S | Player 2: ↑/↓</div>
</div>
<script>
const canvas=document.getElementById('canvas'),ctx=canvas.getContext('2d');
const PW=12, PH=70;

let lPad={{x:10,y:165,w:PW,h:PH}}, rPad={{x:578,y:165,w:PW,h:PH}};
let ball={{x:300,y:200,r:8,vx:4,vy:3}};
let scoreL=0,scoreR=0,running=false,mode=1;

function draw(){{
  ctx.fillStyle='{palette["grid"]}'; ctx.fillRect(0,0,canvas.width,canvas.height);
  for(let i=0;i<canvas.height;i+=20){{ ctx.fillStyle='rgba(255,255,255,0.1)'; ctx.fillRect(canvas.width/2-1,i,2,12); }}
  ctx.fillStyle='{palette["primary"]}'; ctx.fillRect(lPad.x,lPad.y,lPad.w,lPad.h);
  ctx.fillStyle='{palette["secondary"]}'; ctx.fillRect(rPad.x,rPad.y,rPad.w,rPad.h);
  ctx.fillStyle='{palette["text"]}'; ctx.beginPath(); ctx.arc(ball.x,ball.y,ball.r,0,Math.PI*2); ctx.fill();
  if(!running){{
    ctx.fillStyle='{palette["text"]}'; ctx.font='16px monospace'; ctx.textAlign='center';
    ctx.fillText('Select mode to start',canvas.width/2,canvas.height/2+40);
  }}
}}

function update(){{
  if(!running) return;
  ball.x+=ball.vx; ball.y+=ball.vy;
  if(ball.y-ball.r<=0||ball.y+ball.r>=canvas.height) ball.vy*=-1;
  if(ball.x-ball.r<=lPad.x+lPad.w&&ball.y>=lPad.y&&ball.y<=lPad.y+lPad.h){{
    ball.vx=Math.abs(ball.vx)*1.05; ball.x=lPad.x+lPad.w+ball.r;
    ball.vy+=(ball.y-lPad.y-lPad.h/2)*0.2;
  }}
  if(ball.x+ball.r>=rPad.x&&ball.y>=rPad.y&&ball.y<=rPad.y+rPad.h){{
    ball.vx=-Math.abs(ball.vx)*1.05; ball.x=rPad.x-ball.r;
    ball.vy+=(ball.y-rPad.y-rPad.h/2)*0.2;
  }}
  if(ball.x<0){{ scoreR++; document.getElementById('scoreR').textContent=scoreR; resetBall(); }}
  if(ball.x>canvas.width){{ scoreL++; document.getElementById('scoreL').textContent=scoreL; resetBall(); }}
  ball.vy=Math.max(-8,Math.min(8,ball.vy));
  if(mode===1){{ let target=rPad.y+rPad.h/2; if(target<ball.y-2) rPad.y+=3.5; else if(target>ball.y+2) rPad.y-=3.5; }}
  rPad.y=Math.max(0,Math.min(canvas.height-rPad.h,rPad.y));
  if(lPad.y<0) lPad.y=0; if(lPad.y>canvas.height-lPad.h) lPad.y=canvas.height-lPad.h;
}}

function resetBall(){{ ball.x=canvas.width/2; ball.y=canvas.height/2; ball.vx=(Math.random()>0.5?4:-4); ball.vy=(Math.random()-0.5)*6; }}

function startGame(m){{ mode=m; scoreL=0; scoreR=0; lPad.y=165; rPad.y=165;
  document.getElementById('scoreL').textContent='0'; document.getElementById('scoreR').textContent='0';
  resetBall(); running=true; requestAnimationFrame(loop);
}}

document.addEventListener('keydown',e=>{{
  if(!running) return;
  switch(e.code){{ case 'KeyW': lPad.y-=15; break; case 'KeyS': lPad.y+=15; break; }}
  if(mode===2){{ switch(e.code){{ case 'ArrowUp': rPad.y-=15; break; case 'ArrowDown': rPad.y+=15; break; }} }}
}});

function loop(){{ update(); draw(); requestAnimationFrame(loop); }}
draw();
</script>
</body>
</html>'''


# ═══════════════════════════════════════════════════════════════
# 2048
# ═══════════════════════════════════════════════════════════════

def _2048_template(spec, design, visuals) -> str:
    palette = visuals.get("color_palette", {
        "background": "#faf8ef", "primary": "#776e65", "secondary": "#cdc1b4",
        "accent": "#f65e3b", "text": "#776e65", "grid": "#bbada0"
    })

    return f'''<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>2048</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{
  background: {palette["background"]};
  display: flex; justify-content: center; align-items: center;
  height: 100vh; font-family: 'Courier New', monospace;
}}
.game-wrapper {{ text-align: center; }}
.header {{
  display: flex; justify-content: space-between; align-items: center;
  padding: 10px 20px; border-radius: 10px 10px 0 0;
  background: {palette["grid"]}; color: #fff;
}}
.header h1 {{ font-size: 30px; }}
.scores {{ display: flex; gap: 8px; }}
.score-box {{
  background: {palette["primary"]}; color: #fff; padding: 6px 14px; border-radius: 6px;
  font-size: 12px; text-align: center;
}}
.score-box .val {{ font-size: 20px; font-weight: bold; }}
#canvas {{ border: 3px solid {palette["grid"]}; border-radius: 0 0 10px 10px; background: {palette["grid"]}; }}
.controls {{ padding: 10px; }}
.btn {{
  padding: 10px 24px; background: {palette["primary"]}; color: #fff;
  border: none; border-radius: 6px; cursor: pointer; font-weight: bold; font-size: 14px;
}}
.btn:hover {{ transform: scale(1.05); }}
.hint {{ color: {palette["text"]}; opacity: 0.6; font-size: 12px; margin-top: 6px; }}
</style>
</head>
<body>
<div class="game-wrapper">
  <div class="header">
    <h1>2048</h1>
    <div class="scores">
      <div class="score-box">SCORE<div class="val" id="score">0</div></div>
      <div class="score-box">BEST<div class="val" id="best">0</div></div>
    </div>
  </div>
  <canvas id="canvas" width="400" height="400"></canvas>
  <div class="controls"><button class="btn" id="resetBtn">NEW GAME</button></div>
  <div class="hint">Arrow Keys / WASD to move tiles</div>
</div>
<script>
const canvas=document.getElementById('canvas'),ctx=canvas.getContext('2d');
const SIZE=4, CS=canvas.width/SIZE;
let grid=[],score=0,best=parseInt(localStorage.getItem('best2048')||'0');
document.getElementById('best').textContent=best;

const TILE_COLORS={{
  2:'#eee4da',4:'#ede0c8',8:'#f2b179',16:'#f59563',32:'#f67c5f',
  64:'#f65e3b',128:'#edcf72',256:'#edcc61',512:'#edc850',1024:'#edc53f',2048:'#edc22e'
}};

function init(){{ grid=Array.from({{length:SIZE}},()=>Array(SIZE).fill(0)); score=0;
  document.getElementById('score').textContent='0'; addTile(); addTile(); draw(); }}

function addTile(){{
  let empty=[]; for(let r=0;r<SIZE;r++) for(let c=0;c<SIZE;c++) if(grid[r][c]===0) empty.push({{r,c}});
  if(empty.length){{ let p=empty[Math.floor(Math.random()*empty.length)];
    grid[p.r][p.c]=Math.random()<0.9?2:4; }}
}}

function draw(){{
  ctx.fillStyle='{palette["grid"]}'; ctx.fillRect(0,0,canvas.width,canvas.height);
  for(let r=0;r<SIZE;r++) for(let c=0;c<SIZE;c++){{
    let v=grid[r][c], color=TILE_COLORS[v]||'{palette["secondary"]}';
    ctx.fillStyle=color; ctx.fillRect(c*CS+4,r*CS+4,CS-8,CS-8);
    ctx.roundRect(c*CS+4,r*CS+4,CS-8,CS-8,6); ctx.fill();
    if(v){{ ctx.fillStyle=v<=4?'{palette["text"]}':'#fff'; ctx.font=`bold ${{v>=1000?28:32}}px monospace`;
      ctx.textAlign='center'; ctx.textBaseline='middle'; ctx.fillText(v,c*CS+CS/2,r*CS+CS/2); }}
  }}
}}

function slide(row){{ let arr=row.filter(v=>v); for(let i=0;i<arr.length-1;i++)
  if(arr[i]===arr[i+1]){{ arr[i]*=2; score+=arr[i]; arr.splice(i+1,1); }}
  while(arr.length<SIZE) arr.push(0); return arr; }}

function move(dx,dy){{
  let old=JSON.stringify(grid);
  if(dx!==0) for(let r=0;r<SIZE;r++){{ let row=grid[r]; grid[r]=dx>0?slide(row.slice().reverse()).reverse():slide(row); }}
  if(dy!==0) for(let c=0;c<SIZE;c++){{
    let col=grid.map(r=>r[c]); col=dy>0?slide(col.slice().reverse()).reverse():slide(col);
    for(let r=0;r<SIZE;r++) grid[r][c]=col[r];
  }}
  if(old!==JSON.stringify(grid)){{ addTile(); draw();
    document.getElementById('score').textContent=score;
    if(grid.some(r=>r.includes(2048))) alert('You Win! 2048!');
    if(grid.every(r=>r.every(c=>c!==0))){{ let has=false;
      for(let r=0;r<SIZE;r++) for(let c=0;c<SIZE-1;c++) if(grid[r][c]===grid[r][c+1]) has=true;
      for(let c=0;c<SIZE;c++) for(let r=0;r<SIZE-1;r++) if(grid[r][c]===grid[r+1][c]) has=true;
      if(!has){{ ctx.fillStyle='rgba(255,255,255,0.7)'; ctx.fillRect(0,0,canvas.width,canvas.height);
        ctx.fillStyle='{palette["text"]}'; ctx.font='24px monospace'; ctx.textAlign='center';
        ctx.fillText('Game Over!',canvas.width/2,canvas.height/2); }}
    }}
    if(score>best){{ best=score; localStorage.setItem('best2048',best); document.getElementById('best').textContent=best; }}
  }}
}}

document.addEventListener('keydown',e=>{{
  switch(e.code){{ case 'ArrowUp':case 'KeyW': move(0,-1); break;
    case 'ArrowDown':case 'KeyS': move(0,1); break;
    case 'ArrowLeft':case 'KeyA': move(-1,0); break;
    case 'ArrowRight':case 'KeyD': move(1,0); break; }}
}});
document.getElementById('resetBtn').addEventListener('click',init);
init();
</script>
</body>
</html>'''


# ═══════════════════════════════════════════════════════════════
# FLAPPY BIRD
# ═══════════════════════════════════════════════════════════════

def _flappy_template(spec, design, visuals) -> str:
    palette = visuals.get("color_palette", {
        "background": "#70c5ce", "primary": "#f5c518", "secondary": "#2ecc71",
        "accent": "#e74c3c", "text": "#fff", "grid": "#558b2f"
    })

    return f'''<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Flappy Bird</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{
  background: {palette["background"]};
  display: flex; justify-content: center; align-items: center;
  height: 100vh; font-family: 'Courier New', monospace;
}}
.game-wrapper {{ text-align: center; }}
.header {{
  display: flex; justify-content: space-between; padding: 10px 20px;
  background: rgba(0,0,0,0.2); border-radius: 10px 10px 0 0; color: #fff;
}}
.header h1 {{ font-size: 22px; }}
.header span {{ font-size: 22px; font-weight: bold; }}
#canvas {{ border: 3px solid rgba(0,0,0,0.2); border-radius: 0 0 10px 10px; background: {palette["background"]}; }}
.controls {{ padding: 10px; }}
.btn {{
  padding: 10px 24px; background: {palette["primary"]}; color: #333;
  border: none; border-radius: 6px; cursor: pointer; font-weight: bold; font-size: 14px;
}}
.btn:hover {{ transform: scale(1.05); }}
.hint {{ color: #fff; opacity: 0.8; font-size: 12px; margin-top: 6px; }}
</style>
</head>
<body>
<div class="game-wrapper">
  <div class="header">
    <h1>FLAPPY BIRD</h1>
    <span id="score">0</span>
  </div>
  <canvas id="canvas" width="400" height="600"></canvas>
  <div class="controls"><button class="btn" id="startBtn">START</button></div>
  <div class="hint">SPACE / Click to flap!</div>
</div>
<script>
const canvas=document.getElementById('canvas'),ctx=canvas.getContext('2d');
let bird={{x:80,y:250,radius:15,vy:0}};
let pipes=[],score=0,best=parseInt(localStorage.getItem('flappyBest')||'0');
let running=false,frameCount=0;
const GRAVITY=0.4, FLAP=-7, PIPE_GAP=150, PIPE_W=50, PIPE_SPD=2;

function drawBird(){{
  ctx.fillStyle='{palette["primary"]}'; ctx.beginPath();
  ctx.arc(bird.x,bird.y,bird.radius,0,Math.PI*2); ctx.fill();
  ctx.fillStyle='#fff'; ctx.beginPath();
  ctx.arc(bird.x+4,bird.y-4,bird.radius/3,0,Math.PI*2); ctx.fill();
  ctx.fillStyle='#000'; ctx.beginPath();
  ctx.arc(bird.x+6,bird.y-5,2,0,Math.PI*2); ctx.fill();
  ctx.fillStyle='{palette["accent"]}';
  ctx.beginPath(); ctx.moveTo(bird.x+bird.radius,bird.y); ctx.lineTo(bird.x+bird.radius+10,bird.y-2); ctx.lineTo(bird.x+bird.radius,bird.y+2); ctx.fill();
}}

function drawPipe(p){{
  ctx.fillStyle='{palette["secondary"]}'; ctx.fillRect(p.x,0,PIPE_W,p.top);
  ctx.fillRect(p.x-3,p.top-25,PIPE_W+6,25);
  ctx.fillRect(p.x,p.top+105,PIPE_W,canvas.height-p.top-105);
  ctx.fillRect(p.x-3,p.top+105,PIPE_W+6,25);
}}

function drawGround(){{
  ctx.fillStyle='{palette["grid"]}'; ctx.fillRect(0,canvas.height-60,canvas.width,60);
  ctx.fillStyle='#8bc34a'; ctx.fillRect(0,canvas.height-60,canvas.width,8);
}}

function update(){{
  if(!running) return;
  bird.vy+=GRAVITY; bird.y+=bird.vy;
  if(bird.y+bird.radius>canvas.height-60||bird.y-bird.radius<0) gameOver();
  if(frameCount%90===0){{
    let topH=Math.random()*(canvas.height-PIPE_GAP-120)+30;
    pipes.push({{x:canvas.width,top:topH,passed:false}});
  }}
  pipes=pipes.filter(p=>p.x>-PIPE_W);
  pipes.forEach(p=>{{
    p.x-=PIPE_SPD;
    if(!p.passed&&p.x+PIPE_W<bird.x){{ p.passed=true; score++; document.getElementById('score').textContent=score; }}
    if(bird.x+bird.radius>p.x&&bird.x-bird.radius<p.x+PIPE_W){{
      if(bird.y-bird.radius<p.top||bird.y+bird.radius>p.top+PIPE_GAP) gameOver();
    }}
  }});
}}

function draw(){{
  ctx.fillStyle='{palette["background"]}'; ctx.fillRect(0,0,canvas.width,canvas.height);
  pipes.forEach(drawPipe); drawGround(); drawBird();
  if(!running){{
    ctx.fillStyle='rgba(0,0,0,0.5)'; ctx.fillRect(0,0,canvas.width,canvas.height);
    ctx.fillStyle='#fff'; ctx.font='24px monospace'; ctx.textAlign='center';
    ctx.fillText(bird.y<300?'CLICK TO START':'GAME OVER',canvas.width/2,canvas.height/2-20);
    ctx.font='14px monospace'; ctx.fillText('Score: '+score+' | Best: '+best,canvas.width/2,canvas.height/2+10);
  }}
}}

function gameOver(){{
  running=false;
  if(score>best){{ best=score; localStorage.setItem('flappyBest',best); }}
}}

function reset(){{
  bird={{x:80,y:250,radius:15,vy:0}}; pipes=[]; score=0; frameCount=0; running=true;
  document.getElementById('score').textContent='0';
  requestAnimationFrame(loop);
}}

function loop(){{ frameCount++; update(); draw(); requestAnimationFrame(loop); }}

document.addEventListener('keydown',e=>{{ if(e.code==='Space'){{ e.preventDefault(); if(!running) reset(); else bird.vy=FLAP; }} }});
canvas.addEventListener('click',()=>{{ if(!running) reset(); else bird.vy=FLAP; }});
document.getElementById('startBtn').addEventListener('click',reset);
draw();
</script>
</body>
</html>'''
