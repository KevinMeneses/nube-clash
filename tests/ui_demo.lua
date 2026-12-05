-- Corre en un REAPER PROPIO (-newinst; lo lanza tests/captura.py): arma la mezcla de prueba y abre Nube Clash.
-- tests/out/demo_opts.txt = "quien" (seis pistas + accion Quien) o "mezcla" (mix.wav con Nube Clash en la pista).
-- El fader del master va en -inf: no suena (los envios a la pista de analisis son de cada pista, no del master).
local ROOT = debug.getinfo(1, "S").source:match("^@(.*)/[^/]*$")
local OUT = ROOT .. "/out"
local SIG = ROOT .. "/signals/"
local ff = io.open(OUT .. "/fx.txt"); local FX = ff and ff:read("l") or "JS:Nube Clash/nube_clash.jsfx"; if ff then ff:close() end
local o = io.open(OUT .. "/demo_opts.txt"); local MODE = o and o:read("l") or "quien"; if o then o:close() end
NUBE_CLASH_TEST = true
local Q = dofile(ROOT .. "/../Nube Clash - Quien.lua")
-- colores de pista como los pondria un usuario (la de Hats sin color: toma uno de la paleta)
local STEMS = {{"808", 230, 90, 80}, {"Kick", 240, 170, 60}, {"Rhodes", 90, 170, 250}, {"Pad", 170, 120, 240}, {"Voz principal", 120, 220, 140}, {"Hats"}}

local function add_track(name, file, col)
  local i = reaper.CountTracks(0)
  reaper.InsertTrackAtIndex(i, false); local tr = reaper.GetTrack(0, i)
  reaper.GetSetMediaTrackInfo_String(tr, "P_NAME", name, true)
  if col then reaper.SetTrackColor(tr, reaper.ColorToNative(col[1], col[2], col[3])) end
  local item = reaper.AddMediaItemToTrack(tr); local take = reaper.AddTakeToMediaItem(item)
  local s = reaper.PCM_Source_CreateFromFile(SIG .. file .. ".wav")
  reaper.SetMediaItemTake_Source(take, s)
  reaper.SetMediaItemInfo_Value(item, "D_LENGTH", reaper.GetMediaSourceLength(s))
  return tr, reaper.GetMediaSourceLength(s)
end

local function setup()
  reaper.Main_OnCommand(40859, 0)
  reaper.SetMediaTrackInfo_Value(reaper.GetMasterTrack(0), "D_VOL", 0)
  local len, tr, fx
  if MODE == "mezcla" then
    tr, len = add_track("Mezcla", "mix")
    fx = reaper.TrackFX_AddByName(tr, FX, false, -1)
  else
    local tracks = {}
    for i, s in ipairs(STEMS) do
      local file = s[1] == "Voz principal" and "Voz" or s[1]
      tracks[i], len = add_track(s[1], file, s[2] and {s[2], s[3], s[4]} or nil)
    end
    tr, fx = Q.arm(0, tracks, FX)
  end
  reaper.TrackFX_Show(tr, fx, 3)
  reaper.GetSet_LoopTimeRange(true, true, 0, len, false)
  reaper.SetEditCurPos(0, false, false); reaper.GetSetRepeat(1); reaper.OnPlayButton()
  local f = io.open(OUT .. "/ui.txt", "w"); f:write("fx ", fx, "\ndone\n"); f:close()
end
local t0, ready = reaper.time_precise(), false
local function loop()
  if not ready and reaper.time_precise() - t0 > 3 then ready = true; setup() end
  reaper.defer(loop)
end
loop()
