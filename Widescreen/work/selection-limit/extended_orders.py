"""Offline prototype only. No game hooks or process writes.
Keep the native 12-unit protocol intact while planning a larger logical order.
Integration must intercept selection changes and ALL subsequent commands, reserve
queue bytes on the game thread, and call commit only after atomic enqueue succeeds.
"""
from collections import deque
from dataclasses import dataclass
import struct

@dataclass(frozen=True)
class Transaction:
    packets: tuple[bytes, ...]
    @property
    def size(self): return sum(map(len, self.packets))
    @property
    def payload(self): return b''.join(self.packets)


def select_packet(ids):
    ids=tuple(ids)
    if len(ids)>12: raise ValueError('Native selection packet overflow')
    if any(not 0 < n <= 0xffffffff for n in ids): raise ValueError('Invalid generation-aware unit ID')
    return bytes((0x63,len(ids)))+b''.join(struct.pack('<I',n) for n in ids)

class ExtendedOrders:
    def __init__(self):
        self.match=None
        self.pending=deque()
        self.next_token=0
        self.reservation=None

    def reset(self, match):
        self.match=match
        self.pending.clear()
        self.reservation=None
        self.next_token+=1

    def add_order(self, match, ids, order, visible_ids):
        if match!=self.match: raise ValueError('Stale match')
        ids=tuple(dict.fromkeys(ids))
        order=bytes(order)
        if not order or order[0] in (0x63,0x64,0x65):
            raise ValueError('Expected an intercepted unit order, not a selection message')
        # Construct the complete transaction before modifying the pending list.
        groups=[ids[i:i+12] for i in range(0,len(ids),12)]
        restore=select_packet(visible_ids)
        transactions=[Transaction((select_packet(g),order,restore)) for g in groups]
        if any(t.size>496 for t in transactions): raise ValueError('Order exceeds native queue budget')
        self.pending.extend(transactions)

    def reserve(self, free_bytes):
        if self.reservation is not None: raise RuntimeError('Uncommitted reservation')
        if free_bytes<0: raise ValueError('Negative buffer space')
        budget=0;count=0;packets=[]
        for transaction in self.pending:
            if budget+transaction.size>free_bytes: break
            budget+=transaction.size;count+=1;packets.extend(transaction.packets)
        if not count:return None
        self.next_token+=1
        self.reservation=(self.next_token,count)
        return self.next_token,b''.join(packets)

    def commit(self, token, accepted):
        if self.reservation is None or token!=self.reservation[0]: raise ValueError('Stale reservation')
        _,count=self.reservation
        if accepted:
            for _ in range(count):self.pending.popleft()
        self.reservation=None
