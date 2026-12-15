"""İki PixelBen'i internet üzerinden buluşturan küçük bağlantı katmanı.

Aracı olarak herkese açık, ücretsiz MQTT sunucuları kullanılır: hesap, port açma
ya da aynı wifi gerekmez; iki bilgisayar da sunucuya dışarı doğru bağlanır.
Konu adı ve tüm mesajlar config'teki oda kodundan türetilen anahtarla şifrelenir
ve imzalanır; sunucu ya da başkaları içeriği okuyamaz, sahte mesaj da gönderemez.
Aynı anda iki sunucuya bağlanılır, biri çökerse diğeri taşır (çift gelen mesaj elenir).

Kullanım (Tk ana iş parçacığından):
    link = Link(oda_kodu, kimlik)
    link.set_presence({...})      # "ben buradayım" + görünüş bilgisi (sunucuda saklanır)
    link.send({...})              # anlık olay
    for kind, msg in link.poll(): ...
    link.close()
"""
import hashlib
import hmac
import json
import os
import queue
import socket
import ssl
import threading
import time
from collections import deque

BROKERS = [
    ("broker.hivemq.com", ((1883, False), (8883, True))),
    ("broker.emqx.io", ((1883, False), (8883, True))),
]
KEEPALIVE = 30            # sn; kopan bağlantı ~45 sn içinde fark edilir
READY_TIMEOUT = 10        # sn; bağlanıp da mesajlarımızı iletmeyen sunucuya yeniden bağlanılır
_SENTINEL = object()


def _str(b):
    return len(b).to_bytes(2, "big") + b


def _packet(ptype, body=b""):
    n, rem = len(body), bytearray()
    while True:
        byte, n = n % 128, n // 128
        rem.append(byte | (0x80 if n else 0))
        if not n:
            break
    return bytes([ptype]) + bytes(rem) + body


def _ts(msg):
    t = msg.get("ts")
    return t if isinstance(t, (int, float)) else 0


def _publish(topic, payload, retain=False):
    return _packet(0x30 | (1 if retain else 0), _str(topic.encode()) + payload)


class Crypto:
    """Oda kodundan konu adı + şifreleme/imza anahtarları (yalnızca standart kütüphane)."""

    def __init__(self, code):
        root = hashlib.sha256(("pixelben-oda/" + code).encode()).digest()
        self.topic = "pixelben/" + hmac.new(root, b"konu", "sha256").hexdigest()[:24]
        self.ekey = hmac.new(root, b"sifre", "sha256").digest()
        self.mkey = hmac.new(root, b"imza", "sha256").digest()

    def _stream(self, nonce, data):
        out = bytearray(data)
        for i in range(0, len(out), 32):
            block = hmac.new(self.ekey, nonce + (i // 32).to_bytes(4, "big"), "sha256").digest()
            for j in range(min(32, len(out) - i)):
                out[i + j] ^= block[j]
        return bytes(out)

    def seal(self, obj):
        data = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()
        nonce = os.urandom(12)
        body = nonce + self._stream(nonce, data)
        return body + hmac.new(self.mkey, body, "sha256").digest()[:16]

    def open(self, blob):
        if len(blob) < 29:
            return None
        body, tag = blob[:-16], blob[-16:]
        if not hmac.compare_digest(tag, hmac.new(self.mkey, body, "sha256").digest()[:16]):
            return None
        try:
            obj = json.loads(self._stream(body[:12], body[12:]))
        except ValueError:
            return None
        return obj if isinstance(obj, dict) else None


class _Conn(threading.Thread):
    """Tek bir sunucuya bağlantı: okur, yazar, ping atar, koparsa yeniden bağlanır."""

    def __init__(self, link, index, host, ports):
        super().__init__(daemon=True, name=f"pixelben-net-{host}")
        self.link, self.index, self.host, self.ports = link, index, host, ports
        self.out = queue.Queue()
        self.connected = False
        self.ready = False                            # kendi varlık mesajımız geri geldi
        self.ready_at = 0.0
        self.failed = False                           # son bağlanma denemesi başarısız

    def run(self):
        delay = 2
        while not self.link.closing.is_set():
            sock = self._connect()
            self.failed = sock is None
            if sock:
                try:
                    if self._loop(sock):
                        return                       # düzgün kapandı
                except (OSError, ValueError, IndexError):
                    pass
                finally:
                    if self.ready:
                        delay = 2                    # çalışan bağlantıydı: çabuk yeniden dene
                    self.connected = self.ready = False
                    self.link.inbox.put(("lost", self.index, None))
                    try:
                        sock.close()
                    except OSError:
                        pass
            if self.link.closing.wait(delay):
                return
            delay = min(delay * 2, 60)

    def _connect(self):
        link = self.link
        flags = 0x02 | 0x04 | 0x20                    # temiz oturum, vasiyet, vasiyet saklansın
        body = (_str(b"MQTT") + bytes([4, flags]) + KEEPALIVE.to_bytes(2, "big")
                + _str(link.client_id.encode()) + _str(link.presence_topic.encode())
                + _str(link.will))
        for port, tls in self.ports:
            sock = None
            try:
                sock = socket.create_connection((self.host, port), timeout=10)
                if tls:
                    sock = ssl.create_default_context().wrap_socket(sock,
                                                                   server_hostname=self.host)
                sock.settimeout(10)
                sock.sendall(_packet(0x10, body))
                ack = b""
                while len(ack) < 4:
                    chunk = sock.recv(4 - len(ack))
                    if not chunk:
                        raise OSError("bağlantı kapandı")
                    ack += chunk
                if ack[0] == 0x20 and ack[3] == 0:
                    return sock
            except (OSError, ssl.SSLError):
                pass
            if sock:
                try:
                    sock.close()
                except OSError:
                    pass
        return None

    def _send(self, sock, data):
        sock.settimeout(15)
        sock.sendall(data)
        sock.settimeout(0.2)

    def _loop(self, sock):
        link = self.link
        self._send(sock, _packet(0x82, (1).to_bytes(2, "big")
                                 + _str((link.crypto.topic + "/#").encode()) + b"\x00"))
        self.connected = True
        if link.presence_packet:
            self._send(sock, link.presence_packet)
        last_tx = last_rx = time.monotonic()
        waiting = last_tx if link.presence_packet else None   # varlığımız gönderildi, dönüşü bekleniyor
        buf = b""
        while True:
            while True:                               # bekleyen gönderimler
                try:
                    queued_at, pkt = self.out.get_nowait()
                except queue.Empty:
                    break
                if pkt is _SENTINEL:
                    self._send(sock, _packet(0xE0))   # DISCONNECT: vasiyet yayınlanmaz
                    return True
                if time.monotonic() - queued_at > 10:
                    continue                          # bağlantı kopukken birikmiş eski olay
                self._send(sock, pkt)
                last_tx = time.monotonic()
            if link.closing.is_set():
                return True
            now = time.monotonic()
            if now - last_tx > KEEPALIVE / 2:
                self._send(sock, _packet(0xC0))      # PINGREQ
                last_tx = now
            if now - last_rx > KEEPALIVE * 1.5 + 5:
                raise OSError("sunucu yanıt vermiyor")
            if not self.ready:
                if waiting is None:
                    waiting = now if link.presence_packet else None
                elif now - waiting > READY_TIMEOUT:
                    # bağlantıyı kabul etti, ping'e de yanıt veriyor ama mesaj iletmiyor
                    raise OSError("sunucu mesajları iletmiyor")
            try:
                data = sock.recv(65536)
            except (socket.timeout, ssl.SSLWantReadError):
                continue
            if not data:
                raise OSError("bağlantı kapandı")
            last_rx = time.monotonic()
            buf += data
            while True:
                pkt, buf = self._parse(buf)
                if pkt is None:
                    break
                self._handle(*pkt)

    @staticmethod
    def _parse(buf):
        if len(buf) < 2:
            return None, buf
        n, mult, i = 0, 1, 1
        while True:
            if i >= len(buf):
                return None, buf
            byte = buf[i]
            n += (byte & 0x7F) * mult
            mult *= 128
            i += 1
            if not byte & 0x80:
                break
            if i > 4:
                raise ValueError("bozuk paket")
        if len(buf) < i + n:
            return None, buf
        return (buf[0], buf[i:i + n]), buf[i + n:]

    def _handle(self, header, body):
        if header >> 4 != 3:                          # yalnız PUBLISH ile ilgileniyoruz
            return
        tlen = int.from_bytes(body[:2], "big")
        topic = body[2:2 + tlen].decode("utf-8", "replace")
        pos = 2 + tlen + (2 if (header >> 1) & 3 else 0)
        link = self.link
        msg = link.crypto.open(body[pos:])
        if msg is None:
            return
        if topic == link.presence_topic:
            # kendi güncel varlık mesajımız geri geldi: bu sunucu aboneliğimizi kurdu ve
            # mesajları gerçekten iletiyor (odadakilerin saklı mesajları da bununla gelir)
            if msg.get("b") == link.boot and not self.ready:
                self.ready_at = time.monotonic()
                self.ready = True
            return
        link.inbox.put(("msg", self.index, (topic, msg)))


class Link:
    def __init__(self, code, my_id):
        self.crypto = Crypto(code)
        self.id = my_id
        self.boot = os.urandom(4).hex()
        self.client_id = "pxb-" + os.urandom(6).hex()
        self.presence_topic = f"{self.crypto.topic}/p/{my_id}"
        self.event_topic = f"{self.crypto.topic}/e"
        self.will = self.crypto.seal({"id": my_id, "on": 0})
        self.presence_packet = None
        self.inbox = queue.Queue()
        self.closing = threading.Event()
        self.seq = 0
        self.seen = deque(maxlen=400)
        self.peers = {}                              # sunucu -> {kimlik: son varlık mesajı}
        self.conns = [_Conn(self, i, host, ports) for i, (host, ports) in enumerate(BROKERS)]
        for c in self.conns:
            c.start()

    # ---------------------------------------------------------------- gönderme
    def _broadcast(self, pkt):
        for c in self.conns:
            if c.connected:
                c.out.put((time.monotonic(), pkt))

    def set_presence(self, info):
        """Sunucuda saklanan 'buradayım' mesajı; sonradan bağlanan da hemen görür."""
        payload = self.crypto.seal({**info, "id": self.id, "b": self.boot, "on": 1,
                                    "ts": time.time()})
        self.presence_packet = _publish(self.presence_topic, payload, retain=True)
        self._broadcast(self.presence_packet)

    def send(self, event):
        self.seq += 1
        payload = self.crypto.seal({**event, "id": self.id, "b": self.boot, "s": self.seq})
        self._broadcast(_publish(self.event_topic, payload))

    @property
    def connected(self):
        """En az bir sunucu bağlı ve mesajlarımızı gerçekten iletiyor."""
        return any(c.ready for c in self.conns)

    @property
    def offline(self):
        """Hiçbir sunucuya ulaşılamıyor (her birine en az bir kez denendi)."""
        return all(c.failed for c in self.conns)

    def ready_for(self):
        """Kaç saniyedir en az bir sunucu mesajlarımızı iletiyor (hiçbiri iletmiyorsa -1)."""
        t = [c.ready_at for c in self.conns if c.ready]
        return time.monotonic() - min(t) if t else -1.0

    # ---------------------------------------------------------------- alma
    def poll(self):
        """Gelenleri ("event", mesaj) ve değişen eş durumunu ("peers", {kimlik: varlık}) verir."""
        changed = False
        while True:
            try:
                kind, index, data = self.inbox.get_nowait()
            except queue.Empty:
                break
            if kind == "lost":
                changed |= bool(self.peers.pop(index, None))
                continue
            topic, msg = data
            sender = msg.get("id")
            if not isinstance(sender, str) or sender == self.id:
                continue
            if topic == self.event_topic:
                key = (sender, msg.get("b"), msg.get("s"))
                if key in self.seen:
                    continue
                self.seen.append(key)
                yield "event", msg
            elif topic == f"{self.crypto.topic}/p/{sender}":
                self.peers.setdefault(index, {})[sender] = msg
                changed = True
        if changed:
            yield "peers", self.online_peers()

    def online_peers(self):
        """Herhangi bir sunucuda 'çevrimiçi' görünen eşler; en güncel bilgileriyle."""
        best = {}
        for table in self.peers.values():
            for pid, msg in table.items():
                if msg.get("on") and (pid not in best
                                      or _ts(msg) > _ts(best[pid])):
                    best[pid] = msg
        return best

    def close(self):
        """Kapanırken 'çevrimdışı' bırakır ve bağlantıları düzgünce kapatır."""
        offline = _publish(self.presence_topic, self.crypto.seal({"id": self.id, "on": 0}),
                           retain=True)
        now = time.monotonic()
        for c in self.conns:
            c.out.put((now, offline))
            c.out.put((now, _SENTINEL))
        self.closing.set()                            # kopuk olanlar beklemeden çıksın
        deadline = now + 1.5
        for c in self.conns:
            c.join(max(0.0, deadline - time.monotonic()))
