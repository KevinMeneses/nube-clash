-- Nube Clash: Quien
-- Con las pistas seleccionadas (hasta 16) arma una pista de analisis oculta: cada pista le llega por un envio
-- post-fader a su par de canales (1/2, 3/4, ...) y Nube Clash ve por separado quien pone cada zona y que pares se
-- pisan. Correrla otra vez desarma todo (borra la pista de analisis y sus envios). Las pistas no cambian.
-- Parte de Nube Clash (https://github.com/KevinMeneses/nube-clash). GPL-3.0-or-later.

local M = {}
M.FX = "JS:Nube Clash/nube_clash.jsfx"
M.MAXT = 16
M.NMW = 40   -- por pista en gmem: r, g, b, largo, bytes del nombre
local TAG = "P_EXT:NubeClash"

-- colores para pistas sin color propio
local PAL = {
  {255, 120, 110}, {110, 200, 255}, {255, 200, 90}, {140, 230, 140}, {200, 140, 255}, {255, 150, 210},
  {100, 225, 210}, {240, 240, 120}, {255, 170, 120}, {150, 170, 255}, {190, 230, 100}, {230, 120, 180},
  {120, 255, 180}, {255, 220, 170}, {170, 200, 220}, {220, 170, 120},
}

function M.find(proj)
  for i = 0, reaper.CountTracks(proj) - 1 do
    local tr = reaper.GetTrack(proj, i)
    local _, v = reaper.GetSetMediaTrackInfo_String(tr, TAG, "", false)
    if v == "analisis" then return tr end
  end
end

function M.disarm(proj)
  local an = M.find(proj)
  if an then reaper.DeleteTrack(an) end
  return an ~= nil
end

local function track_rgb(tr, i)
  local c = reaper.GetTrackColor(tr)
  if c ~= 0 then return reaper.ColorFromNative(c) end
  local p = PAL[(i - 1) % #PAL + 1]
  return p[1], p[2], p[3]
end

-- tracks: lista de MediaTrack. Devuelve la pista de analisis, el indice del FX y la sesion (o nil y un mensaje).
function M.arm(proj, tracks, fxname)
  if #tracks == 0 then return nil, "Selecciona las pistas que quieres revisar (hasta 16) y corre la accion otra vez." end
  local n = math.min(#tracks, M.MAXT)
  local idx = reaper.CountTracks(proj)
  reaper.InsertTrackAtIndex(idx, false)
  local an = reaper.GetTrack(proj, idx)
  reaper.GetSetMediaTrackInfo_String(an, "P_NAME", "Nube Clash (analisis)", true)
  reaper.GetSetMediaTrackInfo_String(an, TAG, "analisis", true)
  reaper.SetMediaTrackInfo_Value(an, "I_NCHAN", math.max(2, 2 * n))
  reaper.SetMediaTrackInfo_Value(an, "B_MAINSEND", 0)       -- no suena: solo mide
  reaper.SetMediaTrackInfo_Value(an, "B_SHOWINTCP", 0)
  reaper.SetMediaTrackInfo_Value(an, "B_SHOWINMIXER", 0)
  for i = 1, n do
    local s = reaper.CreateTrackSend(tracks[i], an)
    reaper.SetTrackSendInfo_Value(tracks[i], 0, s, "I_SENDMODE", 0)       -- post-fader: el nivel con que suena en la mezcla
    reaper.SetTrackSendInfo_Value(tracks[i], 0, s, "D_VOL", 1)
    reaper.SetTrackSendInfo_Value(tracks[i], 0, s, "I_SRCCHAN", 0)        -- 1/2 de la pista
    reaper.SetTrackSendInfo_Value(tracks[i], 0, s, "I_DSTCHAN", 2 * (i - 1))
  end
  local fx = reaper.TrackFX_AddByName(an, fxname or M.FX, false, -1)
  if fx < 0 then
    reaper.DeleteTrack(an)
    return nil, "No encontre el FX Nube Clash (JS: Nube Clash). Instalalo con ReaPack o ./install.sh."
  end
  -- nombres y colores por gmem; la sesion evita que otra instancia los tome
  math.randomseed(math.floor(reaper.time_precise() * 1000) % 2147483647)
  local sess = math.random(1, 999999)
  reaper.gmem_attach("NubeClash")
  for i = 1, n do
    local _, name = reaper.GetTrackName(tracks[i])
    local r, g, b = track_rgb(tracks[i], i)
    local base = 100 + (i - 1) * M.NMW
    local len = math.min(#name, M.NMW - 4)
    -- no cortar un caracter UTF-8 por la mitad
    while len > 0 and len < #name and (name:byte(len + 1) & 0xC0) == 0x80 do len = len - 1 end
    reaper.gmem_write(base, r); reaper.gmem_write(base + 1, g); reaper.gmem_write(base + 2, b); reaper.gmem_write(base + 3, len)
    for k = 1, len do reaper.gmem_write(base + 3 + k, name:byte(k)) end
  end
  reaper.gmem_write(1, n)
  reaper.gmem_write(2, reaper.gmem_read(2) + 1)
  reaper.gmem_write(0, sess)
  reaper.TrackFX_SetParam(an, fx, 0, sess)
  return an, fx, sess
end

function M.selected(proj)
  local t = {}
  for i = 0, reaper.CountSelectedTracks(proj) - 1 do
    local tr = reaper.GetSelectedTrack(proj, i)
    local _, v = reaper.GetSetMediaTrackInfo_String(tr, TAG, "", false)
    if v ~= "analisis" then t[#t + 1] = tr end
  end
  return t
end

-- las pruebas cargan este archivo con NUBE_CLASH_TEST = true y usan las funciones
if NUBE_CLASH_TEST then return M end

local _, _, sec, cmd = reaper.get_action_context()
reaper.Undo_BeginBlock()
reaper.PreventUIRefresh(1)
local proj = 0
if M.disarm(proj) then
  reaper.SetToggleCommandState(sec, cmd, 0)
  reaper.PreventUIRefresh(-1)
  reaper.TrackList_AdjustWindows(false)
  reaper.Undo_EndBlock("Nube Clash: desarmar Quien", -1)
else
  local tracks = M.selected(proj)
  local an, fx_or_msg = M.arm(proj, tracks)
  reaper.PreventUIRefresh(-1)
  reaper.TrackList_AdjustWindows(false)
  if an then
    reaper.SetToggleCommandState(sec, cmd, 1)
    reaper.TrackFX_Show(an, fx_or_msg, 3)   -- ventana flotante
    if #tracks > M.MAXT then
      reaper.MB(("Nube Clash revisa hasta %d pistas: tome las primeras %d de las %d seleccionadas."):format(M.MAXT, M.MAXT, #tracks), "Nube Clash", 0)
    end
    reaper.Undo_EndBlock("Nube Clash: armar Quien", -1)
  else
    reaper.Undo_EndBlock("Nube Clash: Quien", -1)
    reaper.MB(fx_or_msg, "Nube Clash", 0)
  end
end
reaper.RefreshToolbar2(sec, cmd)
