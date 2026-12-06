-- CPU (renders de 60 s; las señales de 12 s se repiten). Escribe tests/out/perf.txt
-- Mezcla: 10 instancias sobre mix.wav. Quien: una instancia con 6 y con 16 pistas, contra el mismo proyecto sin armar.
local ROOT = debug.getinfo(1, "S").source:match("^@(.*)/[^/]*$")
local OUT = ROOT .. "/out"; local SIG = ROOT .. "/signals/"
os.execute('mkdir -p "' .. OUT .. '"')
local ff = io.open(OUT .. "/fx.txt"); local FX = ff and ff:read("l") or "JS:Nube Clash/nube_clash.jsfx"; if ff then ff:close() end
NUBE_CLASH_TEST = true
local Q = dofile(ROOT .. "/../Nube Clash - Quien.lua")
local f = io.open(OUT .. "/perf.txt", "w")
local SECS = 60
reaper.Main_OnCommand(40859, 0)
reaper.GetSetProjectInfo(0, "PROJECT_SRATE", 48000, true)
reaper.GetSetProjectInfo(0, "PROJECT_SRATE_USE", 1, true)
local function clear() for i = reaper.CountTracks(0) - 1, 0, -1 do reaper.DeleteTrack(reaper.GetTrack(0, i)) end end
local function add(file)
  local i = reaper.CountTracks(0); reaper.InsertTrackAtIndex(i, false); local tr = reaper.GetTrack(0, i)
  local item = reaper.AddMediaItemToTrack(tr); local take = reaper.AddTakeToMediaItem(item)
  reaper.SetMediaItemTake_Source(take, reaper.PCM_Source_CreateFromFile(SIG .. file .. ".wav"))
  reaper.SetMediaItemInfo_Value(item, "B_LOOPSRC", 1); reaper.SetMediaItemInfo_Value(item, "D_LENGTH", SECS)
  return tr
end
local function render(name)
  os.remove(OUT .. "/" .. name .. ".wav")
  reaper.GetSetProjectInfo(0, "RENDER_SETTINGS", 0, true); reaper.GetSetProjectInfo(0, "RENDER_BOUNDSFLAG", 1, true)
  reaper.GetSetProjectInfo(0, "RENDER_SRATE", 48000, true)
  reaper.GetSetProjectInfo_String(0, "RENDER_FILE", OUT, true); reaper.GetSetProjectInfo_String(0, "RENDER_PATTERN", name, true)
  local t0 = reaper.time_precise(); reaper.Main_OnCommand(42230, 0); return reaper.time_precise() - t0
end
local function pct(t, t0, n) return (t - t0) / SECS / n * 100 end
-- mezcla
clear(); local tr = add("mix")
local t0 = render("perf_vacio")
for _ = 1, 10 do reaper.TrackFX_AddByName(tr, FX, false, -1) end
f:write(string.format("mezcla (estereo)             %.2f %% de un nucleo por instancia\n", pct(render("perf_mezcla"), t0, 10)))
-- quien
local STEMS = {"808", "Kick", "Rhodes", "Pad", "Voz", "Hats"}
for _, n in ipairs({6, 16}) do
  clear(); local tracks = {}
  for i = 1, n do tracks[i] = add(STEMS[(i - 1) % 6 + 1]) end
  local b = render("perf_q" .. n .. "_vacio")
  Q.arm(0, tracks, FX)
  f:write(string.format("quien, %2d pistas              %.2f %% de un nucleo (pista de analisis + envios)\n", n, pct(render("perf_q" .. n), b, 1)))
  Q.disarm(0)
end
clear()
reaper.Main_SaveProjectEx(0, OUT .. "/_tmp_perf.rpp", 0); reaper.Main_openProject("noprompt:" .. OUT .. "/_tmp_perf.rpp"); reaper.Main_OnCommand(40860, 0)
f:write("done\n"); f:close()
