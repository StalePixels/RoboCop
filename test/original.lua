-- Plays the original on an emulated Spectrum +3 and writes its state for each
-- pass of the main loop, for compare.py. original.sh runs it.
--   ROBO_SCENE  the scene to start in        ROBO_OUT   folder for the results
--   ROBO_KEYFILE  keys: a line "from:to:bits" for each change, in passes.
--               Without it the script plays the scene by itself, and writes
--               keys.txt.
--   ROBO_SEED   another way to play it       ROBO_PASSES  how many passes
--   ROBO_SAFE   1 energy, 2 also ammunition, 3 nothing hurts and the clock stands
-- Addresses are those of docs/map.md.
local out = os.getenv("ROBO_OUT")
local scene = tonumber(os.getenv("ROBO_SCENE"))
local safe = tonumber(os.getenv("ROBO_SAFE") or "0")
local limit = tonumber(os.getenv("ROBO_PASSES") or "100000")
local seed = tonumber(os.getenv("ROBO_SEED") or "1")
local m = manager.machine
local cpu = m.devices[":maincpu"]
local pc = cpu.state["PC"]
local mem = cpu.spaces["program"]
local function r(a) return mem:read_u8(a) end
local function w16(a) return r(a) | r(a + 1) << 8 end
local function field(name)
  for _, p in pairs(m.ioport.ports) do for k, x in pairs(p.fields) do if k == name then return x end end end
end
local space = field("SPACE")

local plan
if os.getenv("ROBO_KEYFILE") then
  plan = {}
  for l in io.lines(os.getenv("ROBO_KEYFILE")) do
    local a, b, k = l:match("^(%d+):(%d+):(%d+)")
    if a then for n = tonumber(a), tonumber(b) - 1 do plan[n] = tonumber(k) end end
  end
end

local log = assert(io.open(out .. "/original.txt", "w"))
local keys_out = not plan and assert(io.open(out .. "/keys.txt", "w"))
local passes, on = 0, false

-- --- the player ------------------------------------------------------------
-- Right 1, left 2, down 4, up 8, fire 16. A route is a list of: keys, may he
-- fire, and the test that ends the step, with the column and row he stands on.
local DATA = { [4] = 0x728d, [7] = 0x74f2 }
local function R(c) return function(co) return co >= c end end
local function L(c) return function(co) return co <= c end end
local function U(q) return function(_, ro) return ro <= q end end
local function D(q) return function(_, ro) return ro >= q end end
local function at_floor() local v = (r(0x7eab) + 0x50) & 255; return v == 40 or v == 80 or v == 120 or v == 160 end
local function LU(q) return function(_, ro) return ro <= q and at_floor() end end
local function LD(q) return function(_, ro) return ro >= q and at_floor() end end
local function on_lift() return r(w16(0x86b6)) == 0x4a and r(0x9cca) == 0 end
local ROUTES = {
  [4] = { {9,1,U(18)}, {1,1,R(20)}, {5,1,D(23)}, {1,1,R(32)}, {9,1,U(18)}, {1,1,R(40)}, {2,1,L(33)}, {10,1,U(13)},
          {2,1,L(26)}, {2,1,L(14)}, {10,1,U(8)}, {2,1,L(6)}, {1,1,R(29)}, {9,1,U(3)}, {1,1,R(37)}, {2,1,L(7)} },
  [7] = { {9,1,LU(8)}, {2,1,L(10)}, {10,1,LU(3)}, {1,1,R(51)}, {5,1,LD(8)}, {2,1,L(35)}, {2,1,on_lift}, {4,0,LD(13)}, {1,1,R(66)} },
}
local step, now, till = 1, 0, 0

local function person(n) return 0x8473 + 11 * n end

local function hostage()                -- the sight goes to the man, then fire
  local x, y, to, v = r(0x7245), r(0x7246), (r(0x8475) >> 2) - 1, 0
  if x < to then v = 1 elseif x > to then v = 2 end
  if y < 8 then v = v | 4 elseif y > 8 then v = v | 8 end
  return v == 0 and 16 or v
end

local function dropped_gun()            -- scene 7 does not end while it is there
  for n = 0, 4 do
    local p = person(n)
    if r(p + 1) == 0x4c and (math.abs(r(p + 3) - 27 - r(0x9cbe)) < 4 or r(p + 8) < 0x80) then
      return r(p + 2) > 64 and 1 or 2
    end
  end
end

local function route(n)
  local list = ROUTES[scene]
  if not list or step > #list then return end
  local at, w = w16(0x86b6) - DATA[scene], r(0x88be)
  if n > 5 and list[step][3](at % w, at // w) then step = step + 1 end
  local s = list[step] or { 1, 1 }
  return s[1] + (((n // 6) % 3 == 0 and s[2] == 1) and 16 or 0)
end

local function fight(c)                 -- turn to somebody and fire, or walk on
  local seen = {}
  for n = 0, 4 do local p = person(n); if r(p + 1) ~= 255 and r(p + 2) < 110 then seen[#seen + 1] = p end end
  if #seen > 0 and c < 75 then
    local p = seen[(seed >> 9) % #seen + 1]
    local x, d = r(p + 2), r(p + 2) >= 60 and 1 or 2
    if r(p + 3) < 80 and r(0x9cbe) > 100 then     -- a window
      local away = math.abs(x - 60)
      return away < 20 and 3 - d or away > 32 and d or d + 24
    end
    return c < 60 and d + 16 or 20
  end
  if scene == 4 and #seen == 0 then return 2 end
  return c < 92 and 1 or 17
end

local function play(n)
  if n < till then return now end
  seed = (seed * 1103515245 + 12345) % 2147483648
  till = n + 1
  if scene == 1 or scene == 8 then now = hostage(); return now end
  local k = scene == 7 and dropped_gun() or route(n)
  if not k then k, till = fight((seed >> 16) % 100), n + 8 + (seed >> 8) % 10 end
  now = k
  return k
end

-- --- the log ----------------------------------------------------------------
local function items(first, last)
  local s = ""
  for a = first, last, 3 do if r(a) ~= 255 then s = s .. string.format("(%02X %d %d)", r(a), r(a + 1), r(a + 2)) end end
  return s
end

local function line()
  local s = string.format("%.4f x=%d,%d y=%d en=%02X tb=%02X leg=%02X k=%02X w=%d clk=%c%c%c%c sc=%c%c%c%c ob=", m.time:as_double(),
    w16(0x88bb), r(0x9cca), r(0x9cbe), r(0x9a72), r(0x9cc3), r(0x9cc4), r(0x86a9), r(0x9cb8),
    r(0x6049), r(0x604a), r(0x604b), r(0x604c), r(0x603a), r(0x603b), r(0x603c), r(0x603d))
  for n = 0, 4 do
    local p = person(n)
    if r(p + 1) ~= 255 then
      s = s .. string.format("[%02X %02X %d %d r%02X%02X t%d e%d k%d]", r(p), r(p + 1), r(p + 2), r(p + 3), r(p + 7), r(p + 6), r(p + 8), r(p + 9), r(p + 10))
    end
  end
  return s .. " b=" .. items(0x843d, 0x844d) .. " e=" .. items(0x844f, 0x8470)
end

-- What a run keeps must be global, or Lua removes it.
Scene_tap = mem:install_write_tap(0x9ccd, 0x9ccd, "scene", function(_, d)
  if d == 0 and pc.value >= 0xac30 and pc.value <= 0xac34 then return scene end      -- the start of a game
end)
Pass_tap = mem:install_read_tap(0x84fb, 0x84fb, "pass", function()
  if not on or pc.value < 0x84f9 or pc.value > 0x84fc then return end
  log:write(line() .. "\n")
  passes = passes + 1
  if r(0x9ccd) ~= scene or passes > limit then log:write("over\n"); m:exit() end
  if safe == 3 then mem:write_u8(0x9a71, 0xc9); mem:write_u8(0x6049, 0x33) end
  if safe >= 2 then
    mem:write_u8(0x9cc0, 0x5a); mem:write_u8(0x9cc1, 0xff)
    if r(0x9cbc) > 0 and r(0x9cbc) < 5 then mem:write_u8(0x84d5, 0x50) end
  end
  if safe >= 1 then mem:write_u8(0x9a72, 0x78) end
  if passes == 1 then                   -- the same chance in both games
    mem:write_u8(0x61a3, 0x00); mem:write_u8(0x61a4, 0xa0)
    for _, a in ipairs { 0x97ef, 0x9773 } do mem:write_u8(a, 0x3e); mem:write_u8(a + 1, 0) end
  end
end)
Keys_tap = mem:install_write_tap(0x86a9, 0x86a9, "keys", function()
  if not on then return end
  local k = plan and (plan[passes] or 0) or not plan and play(passes)
  if keys_out then keys_out:write(string.format("%d:%d:%d\n", passes, passes + 1, k)) end
  return k
end)
local enter, started = field("ENTER"), nil
Frame = emu.add_machine_frame_notifier(function()
  local t = m.time:as_double()
  enter:set_value((t > 3 and t < 3.3) and 1 or 0)         -- the +3's loader
  if t < 44 then return end             -- the menu is there
  started = started or t
  local s = t - started
  if s > 0.5 and not Begun then Begun = true; cpu.state["AF"].value = 0; pc.value = 0xac22 end
  on = on or s > 13.4
  space:set_value((s > 13.5 and s < 14) and 1 or 0)
end)
Stop = emu.add_machine_stop_notifier(function() log:close(); if keys_out then keys_out:close() end end)
