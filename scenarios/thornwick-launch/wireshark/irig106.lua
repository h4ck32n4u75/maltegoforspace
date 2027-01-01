-- Reads the telemetry stream of the exercise in Wireshark. IRIG 106-22, Chapter 10, figure 10-2 (UDP transfer header,
-- format 1, one full packet) and Chapter 11 (packet header, table 11-2; time data packet, format 1, figure 11-14, IRIG-B).
-- It reads only what this exercise uses: one full packet in each datagram. It is not a complete decoder.
local p = Proto("irig106", "IRIG 106 telemetry")
local f = p.fields
f.num   = ProtoField.uint32("irig106.number", "Message sequence number")
f.sync  = ProtoField.uint16("irig106.sync", "Packet sync pattern", base.HEX)
f.chan  = ProtoField.uint16("irig106.channel", "Channel ID")
f.len   = ProtoField.uint32("irig106.length", "Packet length")
f.type  = ProtoField.uint8("irig106.type", "Data type", base.HEX, {[0x11] = "Time data", [0x09] = "Vehicle data (PCM)"})
f.src   = ProtoField.string("irig106.source", "Time source")
f.time  = ProtoField.string("irig106.time", "Time in the packet (UTC)")
f.delay = ProtoField.double("irig106.delay", "Arrival minus time in the packet (seconds)")
local ITS = {[0] = "freewheeling", [3] = "locked to external IRIG time signal", [4] = "locked to external GPS", [5] = "locked to external NTP", [6] = "locked to external PTP"}
function p.dissector(b, pin, tree)
  if b:len() < 28 or b(4, 2):le_uint() ~= 0xEB25 then return 0 end
  pin.cols.protocol = "IRIG 106"
  local t = tree:add(p, b())
  t:add(f.num, b(1, 3), b(1, 3):le_uint())
  t:add_le(f.sync, b(4, 2)); t:add_le(f.chan, b(6, 2)); t:add_le(f.len, b(8, 4)); t:add(f.type, b(19, 1))
  local info = "Number " .. b(1, 3):le_uint()
  if b(19, 1):uint() == 0x11 and b:len() >= 40 then
    local w = b(28, 4):le_uint()
    t:add(f.src, b(28, 4), ITS[math.floor(w / 4096) % 16] or "other")
    local h = function(i) return tonumber(string.format("%x", b(32 + i, 1):uint())) end
    local s = string.format("%02d:%02d:%02d.%02d", h(3), h(2), h(1), h(0))
    t:add(f.time, b(32, 8), s)
    local d = (pin.abs_ts - (h(3) * 3600 + h(2) * 60 + h(1) + h(0) / 100)) % 86400
    t:add(f.delay, b(32, 8), math.floor(d * 1000 + .5) / 1000)
    info = info .. "  TIME " .. s
  end
  pin.cols.info = info
  return b:len()
end
DissectorTable.get("udp.port"):add(6000, p)
