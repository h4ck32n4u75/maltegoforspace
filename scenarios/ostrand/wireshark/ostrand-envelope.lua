-- Reader for the practice captures of Ostrand Space, a hypothetical company for training.
-- SYNTHETIC: nothing here is real. It only shows fields. It sends nothing.
-- UDP port 10001: the invented Ostrand envelope. It is not a CCSDS frame and not the format of a product.
-- UDP port 10002: telemetry of the story, in CCSDS Space Packets.
local oe = Proto("envelope", "Ostrand envelope (invented for this exercise)")
local f = oe.fields
f.mark = ProtoField.string("envelope.mark", "Mark")
f.satellite = ProtoField.uint8("envelope.satellite", "Satellite")
f.number = ProtoField.uint16("envelope.number", "Number")
f.stated = ProtoField.uint16("envelope.stated", "Stated size, in bytes")
f.arrived = ProtoField.uint16("envelope.arrived", "Arrived, in bytes")
f.match = ProtoField.bool("envelope.size_ok", "Stated size and real size are the same")
f.crc = ProtoField.bool("envelope.checksum_ok", "Checksum is correct")

local function crc32(range)
  local crc = 0xFFFFFFFF
  for i = 0, range:len() - 1 do
    crc = bit.bxor(crc, range(i, 1):uint())
    for _ = 1, 8 do
      local low = bit.band(crc, 1)
      crc = bit.rshift(crc, 1)
      if low == 1 then crc = bit.bxor(crc, 0xEDB88320) end
    end
  end
  return bit.bnot(crc)
end

function oe.dissector(buf, pinfo, tree)
  local size = buf:len()
  if size < 12 or buf(0, 2):string() ~= "OE" then return 0 end
  local stated = buf(6, 2):uint()
  pinfo.cols.protocol = "ENVELOPE"
  pinfo.cols.info = string.format("States %d bytes, %d arrived", stated, size)
  local t = tree:add(oe, buf())
  t:add(f.mark, buf(0, 2))
  t:add(f.satellite, buf(2, 1))
  t:add(f.number, buf(4, 2))
  t:add(f.stated, buf(6, 2))
  t:add(f.arrived, buf(), size):set_generated()
  t:add(f.match, buf(6, 2), stated == size):set_generated()
  t:add(f.crc, buf(size - 4, 4), bit.tobit(crc32(buf(0, size - 4))) == bit.tobit(buf(size - 4, 4):uint())):set_generated()
  return size
end

local tm = Proto("ostrand_tm", "Ostrand telemetry (practice reader)")
local g = tm.fields
g.uptime = ProtoField.uint32("ostrand_tm.uptime", "Seconds since the last start")
g.accepted = ProtoField.uint16("ostrand_tm.accepted", "Commands accepted")
g.rejected = ProtoField.uint16("ostrand_tm.rejected", "Commands rejected")
g.restarts = ProtoField.uint16("ostrand_tm.restarts", "Restarts")

function tm.dissector(buf, pinfo, tree)
  if buf:len() < 18 then return 0 end
  pinfo.cols.protocol = "OSTRAND TM"
  pinfo.cols.info = string.format("Uptime %d s, accepted %d, rejected %d, restarts %d", buf(6, 4):uint(),
    buf(10, 2):uint(), buf(12, 2):uint(), buf(14, 2):uint())
  local t = tree:add(tm, buf())
  t:add(g.uptime, buf(6, 4)); t:add(g.accepted, buf(10, 2)); t:add(g.rejected, buf(12, 2)); t:add(g.restarts, buf(14, 2))
  return buf:len()
end

DissectorTable.get("udp.port"):add(10001, oe)
DissectorTable.get("udp.port"):add(10002, tm)
