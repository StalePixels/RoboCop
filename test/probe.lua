-- Reads the game's variables by name, from the link map, and writes one line
-- for each pass of the rules. pinesy-harness runs it as its probe.
--   ROBO_MAP   the link map of the NEX        ROBO_OUT  folder for the results
--   ROBO_KEYS  keys for the player: "from:to:bits,..." in passes
--   ROBO_SCENE start in this scene            ROBO_FROM  the second to start at
--   ROBO_DUMP  passes to save the scenery bank and the sprite tiles at
--   ROBO_GAME  a folder with keys0.txt to keys8.txt: play a whole game with them,
--              then lose the next one, and write game.txt
--   ROBO_PASSES  how many passes, then the last picture is saved
--   ROBO_HZ    60 for the refresh rate of 60 Hz
--   ROBO_RND   the place of the random numbers after the first pass; coin() is 0
local pinesy = ...
local out = os.getenv("ROBO_OUT")
local m = manager.machine
local cpu = m.devices[":maincpu"]
local mem = cpu.spaces["program"]
local sym = {}
for l in io.lines(os.getenv("ROBO_MAP")) do
  local n, a, s = l:match("^_(%S+)%s+= %$(%x+) ; addr, %S+, %S*, %S+, ([%w_]*)")
  if not n then n, a, s = l:match("^%w+_c__(%w+)%s+= %$(%x+) ; addr, %S+, %S*, %S+, ([%w_]*)") end     -- static
  if n then sym[n] = { tonumber(a, 16) & 0xffff, s } end
end
-- the offset in :ram of an address of a section
local main = { [2] = 10, [3] = 11, [4] = 4, [5] = 5, [6] = 0, [7] = 1 }
local function place(a, s)
  local bank, half = s:match("^BANK_(%d+)_?([LH]?)")
  local page
  if bank then
    page = tonumber(bank) * 2 + (half == "H" and 1 or half == "L" and 0 or (a >> 13) - 6)
  else
    page = main[a >> 13]
  end
  return 0x40000 + page * 0x2000 + (a & 0x1fff)
end
local ram
for _, i in pairs(m.devices[":ram"].items) do
  local item = emu.item(i)
  if item.size * item.count >= 0x100000 then ram = item end
end
local function bytes(name, off, n)
  local v = assert(sym[name], name)
  return pinesy.ram_read(place(v[1] + (off or 0), v[2]), n or 1)
end
local function u8(name, off) return bytes(name, off, 1):byte() end
local function u16(name, off) local b = bytes(name, off, 2); return b:byte(1) | b:byte(2) << 8 end
local function save(name, page, n)
  local f = io.open(out .. "/" .. name, "wb")
  for p = page, page + n - 1 do f:write(pinesy.ram_read(0x40000 + p * 0x2000, 0x2000)) end
  f:close()
end
local function poke(name, off, v)
  local s = sym[name]
  local at = place(s[1] + off, s[2])
  ram:write(at, v)
end

local log = io.open(out .. "/pass.txt", "w")
local keys = {}
for a, b, k in (os.getenv("ROBO_KEYS") or ""):gmatch("(%d+):(%d+):(%d+)") do
  keys[#keys + 1] = { tonumber(a), tonumber(b), tonumber(k) }
end
if os.getenv("ROBO_KEYFILE") then
  for l in io.lines(os.getenv("ROBO_KEYFILE")) do
    local a, b, k = l:match("(%d+):(%d+):(%d+)")
    if a then keys[tonumber(a)] = tonumber(k) end      -- one line for each pass
  end
end
local passes, last, saved = 0, -1, {}
local limit = tonumber(os.getenv("ROBO_PASSES") or "400")
local fields = { }
local function key(line, mask)
  for _, x in pairs(m.ioport.ports[":LINE" .. line].fields) do if x.mask == mask then return x end end
end
fields[1], fields[2], fields[4], fields[8], fields[16] = key(6, 2), key(6, 4), key(1, 1), key(2, 1), key(7, 1)

local function wanted(n)
  local v = 0
  if os.getenv("ROBO_KEYFILE") or os.getenv("ROBO_GAME") then return keys[n] or 0 end
  for _, k in ipairs(keys) do if n >= k[1] and n < k[2] then v = k[3] end end
  return v
end

-- From the start-up to the scene: any key, 1 for the keyboard, then SPACE for
-- everything that waits. ROBO_SCENE is written while the directives show.
local one, space = key(3, 1), key(7, 1)
local first_scene = os.getenv("ROBO_SCENE")
local began, clock_first = false, nil
local from = tonumber(os.getenv("ROBO_FROM") or "20")
local function to_scene(t)
  local d = t - from
  if d < 0 then return end
  if u8("clock_min") + u8("clock_sec") > 0 then       -- the wipe: the keys of pass 1
    one:set_value(0)
    for b, x in pairs(fields) do x:set_value((wanted(1) & b) ~= 0 and 1 or 0) end
    return
  end
  space:set_value((d < 0.3 or (d > 2 and d % 0.8 < 0.4)) and 1 or 0)
  one:set_value((d > 1 and d < 1.4) and 1 or 0)
  if first_scene and d > 2 and u8("lives") == 3 then poke("scene", 0, tonumber(first_scene)); poke("energy", 0, 36); poke("ammo", 0, 50) end
end

local sixty = os.getenv("ROBO_HZ") == "60"
local function set_sixty()              -- bit 2 of NextReg 0x05
  local io = cpu.spaces["io"]
  local at = io:read_u8(0x243b)
  io:write_u8(0x243b, 5)
  io:write_u8(0x253b, io:read_u8(0x253b) | 4)
  io:write_u8(0x243b, at)
  sixty = false
end

-- --- a whole game -----------------------------------------------------------
-- Each scene gets its keys and the same start as its recording. The photo-fit
-- is solved from its variables. After the ending the time of scene 0 runs out,
-- a name goes into the high scores, and a new game starts from the menu.
local game = os.getenv("ROBO_GAME")
local events = game and io.open(out .. "/game.txt", "w")
local now_scene, stage, part_now, busy, hit_byte = -1, "play", 6, 0, nil
local enter = key(6, 1)
local function event(what)
  events:write(string.format("%.2f %s scene=%d lives=%d score=%d%d%d%d%d lost=%d\n", m.time:as_double(), what, u8("scene"), u8("lives"),
    u8("score", 0), u8("score", 1), u8("score", 2), u8("score", 3), u8("score", 4), u8("sprites_lost")))
  events:flush()
end
local function release()
  for _, x in pairs(fields) do x:set_value(0) end
  one:set_value(0); enter:set_value(0)
end
local function solve()                  -- the photo-fit
  release()
  if u8("clock_sec") == 0 or u8("clock_sec") >= 40 or u8("target", 5) == 0 then
    space:set_value(m.time:as_double() % 0.8 < 0.4 and 1 or 0); part_now, busy = 6, 40
    return
  end
  if busy > 0 then busy = busy - 1; fields[16]:set_value(busy > 43 and 1 or 0); return end
  if u8("mine", part_now - 1) ~= u8("target", part_now - 1) then fields[1]:set_value(1)
  elseif part_now > 0 then
    busy = 58
    part_now = part_now > 1 and part_now - 1 or 6
  end
end
-- Between the scenes. True when the scene's first pass is over.
local function between(t)
  local sc, d = u8("scene"), t - from
  if d < 0 then return false end
  if stage == "over" then
    release()
    space:set_value((d < 12 and d % 0.8 < 0.4) and 1 or 0)
    enter:set_value((d > 14 and d < 14.4) and 1 or 0)
    one:set_value((d > 30 and d < 30.4) and 1 or 0)
    if d > 31 and u8("lives") == 3 then event("a new game"); stage = "end"; m:exit() end
    return false
  end
  if first_scene and u8("lives") == 3 and d > 2 then
    poke("scene", 0, tonumber(first_scene)); poke("energy", 0, 36); poke("ammo", 0, 50)
    first_scene = nil
  end
  if sc ~= now_scene and u8("lives") > 0 then
    now_scene = sc; event("scene"); passes = 0; last = -1; keys = {}
    if sc ~= 3 then
      for l in io.lines(game .. "/keys" .. sc .. ".txt") do
        local a, _, k = l:match("(%d+):(%d+):(%d+)")
        if a then keys[tonumber(a)] = tonumber(k) end
      end
    end
  end
  if sc == 3 then solve(); return false end
  release()
  if u8("clock_min") + u8("clock_sec") > 0 and u8("play_end") == 0 then
    for b, x in pairs(fields) do x:set_value(((keys[1] or 0) & b) ~= 0 and 1 or 0) end
    local c = u8("clock_min") * 60 + u8("clock_sec")
    clock_first = clock_first or c
    return c ~= clock_first             -- it changes in the first pass
  end
  clock_first = nil
  for n = 1, 3 do poke("ammo", n, 0) end
  space:set_value((d < 0.3 or (d > 2 and d % 0.8 < 0.4)) and 1 or 0)
  one:set_value((d > 1 and d < 1.4) and 1 or 0)
  return false
end

RoboN = emu.add_machine_frame_notifier(function()
  local t = m.time:as_double()
  if t < 8 then return end
  if sixty then set_sixty() end
  if game then
    if stage == "end" then return end
    if began and (u8("play_end") ~= 0 or u8("scene") ~= now_scene) then
      began = false
      if stage == "ending" then stage = "over"; from = t; event("lost")
      elseif now_scene == 8 then stage = "ending"; now_scene = -1; event("ending") end
    end
    if not began then
      began = between(t)
      if not began then return end
      hit_byte = hit_byte or bytes("robo_hit"):byte()
      poke("robo_hit", 0, hit_byte)
      if stage == "ending" then poke("lives", 0, 1); poke("clock_min", 0, 0); poke("clock_sec", 0, 1) end
    end
  end
  if not began then
    local c = u8("clock_min") * 60 + u8("clock_sec")
    clock_first = clock_first or (c > 0 and c or nil)
    if clock_first and c ~= clock_first then began = true else to_scene(t); return end
  end
  local sc = u8("scene")
  local set = sc // 3
  local p = u8("pass_no")
  if not saved[set] and p > 2 and u8("play_end") == 0 then saved[set] = true; save("image" .. set .. ".bin", 62, 6) end
  local part = u8("clock_part")                         -- changes in every pass
  if part == last then return end
  last = part; passes = passes + 1
  if passes == 1 and os.getenv("ROBO_RND") then
    local r = tonumber(os.getenv("ROBO_RND"))
    poke("rnd_at", 0, r & 255); poke("rnd_at", 1, r >> 8)
    poke("coin", 0, 0x3e); poke("coin", 1, 0)      -- always 0
  end
  local safe = os.getenv("ROBO_SAFE")
  if game then safe = stage == "ending" and "0" or "3" end
  if safe == "1" or safe == "2" then poke("energy", 0, 36) end
  if safe == "2" or safe == "3" then poke("ammo", 0, 50) end
  if safe == "3" then poke("robo_hit", 0, 0xc9); poke("clock_min", 0, 3) end
  local want = wanted(passes + 1)
  for b, x in pairs(fields) do x:set_value((want & b) ~= 0 and 1 or 0) end
  local r = bytes("robo", 0, 21)
  local s = string.format("%.4f p=%d sc=%d view=%d,%d st=%d,%d tb=%02X leg=%02X y=%d hand=%d w=%d burst=%d en=%d clk=%d:%02d ammo=%d,%d,%d,%d score=%d%d%d%d%d k=%02X lost=%d ob=",
    t, p, sc, u16("goal_x"), u16("goal_y"), r:byte(1), r:byte(2), r:byte(3), r:byte(4), r:byte(5), r:byte(6), r:byte(8), r:byte(10), u8("energy"), u8("clock_min"), u8("clock_sec"),
    u8("ammo", 0), u8("ammo", 1), u8("ammo", 2), u8("ammo", 3), u8("score", 0), u8("score", 1), u8("score", 2), u8("score", 3), u8("score", 4), want, u8("sprites_lost"))
  if sym.picture_now then       -- pictures shown so far, sprites in this one
    s = s:gsub(" ob=$", string.format(" pic=%d fr=%d spr=%d up=%d ob=", u8("picture_now"), u8("frames"), u8("sprites"), u8("sends")))
  end
  for o = 0, 4 do
    local b = bytes("people", 15 * o, 15)
    if b:byte(2) ~= 255 then s = s .. string.format("[%02X %02X %d %d a%d t%d e%d k%d h%02X]", b:byte(1), b:byte(2), b:byte(3), b:byte(4), b:byte(7), b:byte(8), b:byte(9), b:byte(10), b:byte(6)) end
  end
  s = s .. " b="
  for o = 0, 5 do local b = bytes("shots", 3 * o, 3); if b:byte(1) ~= 255 then s = s .. string.format("(%02X %d %d)", b:byte(1), b:byte(2), b:byte(3)) end end
  s = s .. " e="
  for o = 0, 11 do local b = bytes("theirs", 3 * o, 3); if b:byte(1) ~= 255 then s = s .. string.format("(%02X %d %d)", b:byte(1), b:byte(2), b:byte(3)) end end
  log:write(s .. "\n"); log:flush()
  for n in (os.getenv("ROBO_DUMP") or ""):gmatch("%d+") do      -- the scenery bank and the sprite tiles
    if passes == tonumber(n) then save("bank" .. n .. ".bin", 34, 2); save("tiles" .. n .. ".bin", 72, 4) end
  end
  if passes == limit and not game then pinesy.layer2("end"); log:write("limit\n"); log:flush() end
end)
