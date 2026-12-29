"""The original's memory as the running game has it, from the player's disk.

SETS gives, for each of the three sets, the runs (first address, place in the
stream, length). The stream is the sectors of tracks 3 to 23 in the order of
their numbers. Every byte keeps its place in the file.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DISK = os.path.join(ROOT, 'original', 'Robocop.dsk')
FIRST_TRACK, TRACKS, SECTORS, SIZE = 3, 24, 5, 1024

RESIDENT = [(0x5B00, 0x1865A, 0x0BFB), (0x8000, 0x15C02, 0x2A57)]
SETS = {
    'A': RESIDENT + [(0x6700, 0x0A9E8, 0x18FF), (0xAA57, 0x07C3F, 0x2DA9)],
    'B': RESIDENT + [(0x6700, 0x0F0E8, 0x18FF), (0xAA57, 0x0C33F, 0x2DA9)],
    'C': RESIDENT + [(0x6700, 0x146E8, 0x1518), (0x7C18, 0x01C00, 0x03E7),
                     (0xAA57, 0x1193F, 0x2DE9)],
}


def stream_offsets(disk):
    """The offset in the file of each byte of the stream."""
    offsets, at = [], 256
    for track in range(TRACKS):
        head = disk[at:at + 256]
        if head[:10] != b'Track-Info':
            raise SystemExit(f'track {track}: no track header at {at}')
        place, sectors = at + 256, []
        for n in range(head[21]):
            info = head[24 + 8 * n:32 + 8 * n]
            size = info[6] + 256 * info[7]
            sectors.append((info[2], place, size))
            place += size
        if track >= FIRST_TRACK:
            for _, start, size in sorted(sectors):
                offsets.extend(range(start, start + size))
        at = place
    return offsets


class Original:
    def __init__(self, path=DISK):
        with open(path, 'rb') as f:
            self.disk = f.read()
        self.offsets = stream_offsets(self.disk)

    def place(self, name, address):
        """The offset in the file of an address of a set, or None."""
        for first, stream, length in SETS[name]:
            if first <= address < first + length:
                return self.offsets[stream + address - first]
        return None

    def byte(self, name, address):
        place = self.place(name, address)
        if place is None:
            raise ValueError(f'set {name}: {address:#06x} is not on the disk')
        return self.disk[place]

    def word(self, name, address):
        return self.byte(name, address) | self.byte(name, address + 1) << 8

    def bytes(self, name, address, length):
        return bytes(self.byte(name, address + n) for n in range(length))

    def pieces(self, name, address, length):
        """The same bytes as [offset, length] pieces of the file."""
        out = []
        for n in range(length):
            place = self.place(name, address + n)
            if place is None:
                raise ValueError(f'set {name}: {address + n:#06x} is not on the disk')
            if out and sum(out[-1]) == place:
                out[-1][1] += 1
            else:
                out.append([place, 1])
        return out
