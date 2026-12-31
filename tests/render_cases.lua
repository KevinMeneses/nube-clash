-- Casos de Nube Clash. Uso: tests/run.sh (abre un REAPER propio con -newinst; escribe tests/out/log.txt)
-- Modo Quien: arma la pista de analisis con la accion de verdad ("Nube Clash - Quien.lua"), renderiza, lee las
-- lecturas y lo que la instancia deja en gmem, revisa la pista oculta y la desarma.
local ROOT = debug.getinfo(1, "S").source:match("^@(.*)/[^/]*$")
local OUT = ROOT .. "/out"
local SIG = ROOT .. "/signals/"
local ff = io.open(OUT .. "/fx.txt"); local FX = ff and ff:read("l") or "JS:Nube Clash/nube_clash.jsfx"; if ff then ff:close() end
local METER = "JS:Nube Meter/nube_meter.jsfx"
os.execute('mkdir -p "' .. OUT .. '"')
local logf = io.open(OUT .. "/log.txt", "w")
local function log(...) local t = {} for _, v in ipairs({...}) do t[#t + 1] = tostring(v) end logf:write(table.concat(t, " "), "\n") logf:flush() end
NUBE_CLASH_TEST = true
local Q = dofile(ROOT .. "/../Nube Clash - Quien.lua")

local STEMS = {"808", "Kick", "Rhodes", "Pad", "Voz", "Hats"}
local STEMS_ANCHO = {"808ancho", "Kick", "Rhodes", "Pad", "Voz", "Hats"}
-- {nombre, modo, señales, parámetros}
local CASES = {
  {"who", "quien", STEMS, {}},
  {"who_ancho", "quien", STEMS_ANCHO, {}},
  {"fase", "quien", {"KickF", "BajoF", "InvA", "InvB", "IguA", "IguB", "RuiA", "RuiB"}, {}},
  {"mix", "mezcla", {"mix"}, {}},
  {"mix_c3", "mezcla", {"mix"}, {[2] = 3}},
  {"silence", "mezcla", {"silence"}, {}},
  {"meter", "meter", {"mix"}, {}},
}

local of = io.open(OUT .. "/only.txt"); local only = of and of:read("l") or nil; if of then of:close() end
log("fx", FX)

local function clear_project()
  for i = reaper.CountTracks(0) - 1, 0, -1 do reaper.DeleteTrack(reaper.GetTrack(0, i)) end
end
local function add_track(name, file)
  local i = reaper.CountTracks(0)
  reaper.InsertTrackAtIndex(i, false); local tr = reaper.GetTrack(0, i)
  reaper.GetSetMediaTrackInfo_String(tr, "P_NAME", name, true)
  local item = reaper.AddMediaItemToTrack(tr); local take = reaper.AddTakeToMediaItem(item)
  local s = reaper.PCM_Source_CreateFromFile(SIG .. file .. ".wav")
  reaper.SetMediaItemTake_Source(take, s)
  reaper.SetMediaItemInfo_Value(item, "D_POSITION", 0)
  reaper.SetMediaItemInfo_Value(item, "D_LENGTH", reaper.GetMediaSourceLength(s))
  reaper.SetMediaItemInfo_Value(item, "D_FADEINLEN", 0); reaper.SetMediaItemInfo_Value(item, "D_FADEOUTLEN", 0)
  reaper.UpdateItemInProject(item)
  return tr
end
local function render(name)
  local file = OUT .. "/" .. name .. ".wav"; os.remove(file)
  reaper.GetSetProjectInfo(0, "RENDER_SETTINGS", 0, true)
  reaper.GetSetProjectInfo(0, "RENDER_BOUNDSFLAG", 1, true)
  reaper.GetSetProjectInfo(0, "RENDER_SRATE", 48000, true)
  reaper.GetSetProjectInfo(0, "RENDER_CHANNELS", 2, true)
  reaper.GetSetProjectInfo(0, "RENDER_TAILFLAG", 0, true)
  reaper.GetSetProjectInfo_String(0, "RENDER_FORMAT", "ZXZhdyAAAQ==", true)   -- wav float 32
  reaper.GetSetProjectInfo_String(0, "RENDER_FILE", OUT, true)
  reaper.GetSetProjectInfo_String(0, "RENDER_PATTERN", name, true)
  reaper.Main_OnCommand(42230, 0)
end
-- al parar, el plugin recalcula con todo lo que sono (en el hilo de audio, un poco despues del render):
-- esperar a que la lectura de muestras analizadas no cambie en 0.6 s
local function settle(tr, fx)
  local t0 = reaper.time_precise(); local last = reaper.TrackFX_GetParam(tr, fx, 30); local tl = t0
  while reaper.time_precise() - t0 < 5 do
    local v = reaper.TrackFX_GetParam(tr, fx, 30)
    if v ~= last then last = v; tl = reaper.time_precise() end
    if reaper.time_precise() - tl > 0.6 then break end
  end
end
local function params(tr, fx, n)
  local v = {}
  for k = 1, n do v[#v + 1] = string.format("%d=%.10g", k, reaper.TrackFX_GetParam(tr, fx, k - 1)) end
  return table.concat(v, " ")
end

reaper.Main_OnCommand(40859, 0) -- nueva pestaña
reaper.GetSetProjectInfo(0, "PROJECT_SRATE", 48000, true)
reaper.GetSetProjectInfo(0, "PROJECT_SRATE_USE", 1, true)
reaper.gmem_attach("NubeClash")

for _, c in ipairs(CASES) do
  local name, mode, sigs, prm = c[1], c[2], c[3], c[4]
  local sel = not only
  if only then for pat in only:gmatch("[^,]+") do if name:find(pat) then sel = true end end end
  if sel then
    clear_project()
    if mode == "quien" then
      local tracks = {}
      for i, s in ipairs(sigs) do tracks[i] = add_track(name == "fase" and s or STEMS[i], s) end
      local an, fx, sess = Q.arm(0, tracks, FX)
      if not an then log("ERROR", name, fx) else
        for k, v in pairs(prm) do reaper.TrackFX_SetParam(an, fx, k - 1, v) end
        render(name); settle(an, fx)
        log("caso", name, params(an, fx, 31))
        local g = {}
        for i = 1000, 1999 do local v = reaper.gmem_read(i); if v ~= 0 then g[#g + 1] = string.format("%d=%.10g", i, v) end end
        log("gmem", name, table.concat(g, " "))
        local ns = 0; for _, tr in ipairs(tracks) do ns = ns + reaper.GetTrackNumSends(tr, 0) end
        log("estructura", name, string.format("nchan=%d mainsend=%d tcp=%d mcp=%d sends=%d receives=%d sesion=%d param1=%d dst6=%d",
          reaper.GetMediaTrackInfo_Value(an, "I_NCHAN"), reaper.GetMediaTrackInfo_Value(an, "B_MAINSEND"),
          reaper.GetMediaTrackInfo_Value(an, "B_SHOWINTCP"), reaper.GetMediaTrackInfo_Value(an, "B_SHOWINMIXER"),
          ns, reaper.GetTrackNumSends(an, -1), sess, reaper.TrackFX_GetParam(an, fx, 0),
          reaper.GetTrackSendInfo_Value(tracks[6], 0, 0, "I_DSTCHAN")))
        local found = Q.find(0) ~= nil
        Q.disarm(0)
        local ns2 = 0; for _, tr in ipairs(tracks) do ns2 = ns2 + reaper.GetTrackNumSends(tr, 0) end
        log("desarmado", name, string.format("encontrada=%s pistas=%d sends=%d quedo=%s", tostring(found), reaper.CountTracks(0), ns2, tostring(Q.find(0) ~= nil)))
      end
    else
      local tr = add_track(sigs[1], sigs[1])
      local fx = reaper.TrackFX_AddByName(tr, mode == "meter" and METER or FX, false, -1)
      if fx < 0 then log("ERROR no cargó el FX", name) else
        for k, v in pairs(prm) do reaper.TrackFX_SetParam(tr, fx, k - 1, v) end
        render(name); if mode ~= "meter" then settle(tr, fx) end
        log("caso", name, params(tr, fx, mode == "meter" and 40 or 31))
      end
    end
  end
end
clear_project()
reaper.Main_SaveProjectEx(0, OUT .. "/_tmp_test.rpp", 0)
reaper.Main_openProject("noprompt:" .. OUT .. "/_tmp_test.rpp")
reaper.Main_OnCommand(40860, 0) -- cerrar pestaña
log("done")
logf:close()
