"""Compact wrist packet used only by the dashboard's --wrist-log simulation.

The real boot-to-wrist packet is PodStatus (docs/protocol.md).
"""
import struct
from zlib import crc32

BODY = struct.Struct('<2sBIIBBhHh')
CUES = ('HOLD','OUTBOUND','U-TURN','LEFT','RIGHT','STRAIGHT','NEAR START','OFF ROUTE','WAIT FOR STANCE')
ALARMS = ('OK','PRE-ALARM','ALARM','MAYDAY')


def encode(seq, ms, cue, alarm, angle, metres, floor):
    code = CUES.index(cue) if cue in CUES else 0
    valid = code in (2,3,4,5)
    body = BODY.pack(b'SW',1,seq & 0xffffffff,ms & 0xffffffff,code,
                     ALARMS.index(alarm),round(angle*10) if valid else -32768,
                     round(metres*100) if valid else 65535,floor)
    return body + struct.pack('<I',crc32(body))


def decode(packet):
    if len(packet)!=BODY.size+4 or crc32(packet[:-4])!=int.from_bytes(packet[-4:],'little'):
        raise ValueError('bad length or CRC')
    magic,v,seq,ms,c,a,angle,cm,floor = BODY.unpack(packet[:-4])
    if magic!=b'SW' or v!=1 or c>=len(CUES) or a>=len(ALARMS):
        raise ValueError('bad header or enum')
    if c in (2,3,4,5):
        if abs(angle)>1800 or cm>200:
            raise ValueError('bad direction')
    elif (angle,cm)!=(-32768,65535):
        raise ValueError('unexpected direction')
    return seq,ms,CUES[c],ALARMS[a],angle,cm,floor


class Receiver:
    def __init__(self):
        self.seq = self.last = self.value = None

    def accept(self, packet, now):
        data = decode(packet)
        if self.seq is not None and not 0 < (data[0]-self.seq)&0xffffffff < 2**31:
            return False
        self.seq,self.last,self.value = data[0],now,data
        return True

    def current(self, now):
        return self.value if self.last is not None and 0<=now-self.last<1 else None
