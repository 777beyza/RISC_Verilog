# memory.py


class RegisterFile:
    def __init__(self):
        # 8 adet 16-bitlik register (Başlangıçta hepsi 0)
        self.registers = [0] * 8

    def read(self, reg_num):
        """Register'dan değer okur."""
        return self.registers[reg_num]

    def write(self, reg_num, value):
        """Register'a değer yazar (R0 hariç)."""
        if reg_num == 0:
            return  # R0 değiştirilemez, her zaman 0'dır.

        # 16-bit sınırlandırması (Overflow kontrolü - opsiyonel ama iyi olur)
        self.registers[reg_num] = value & 0xFFFF

    def dump(self):
        """Tüm registerların içeriğini gösterir (Debug için)."""
        print("\n[Register File]")
        for i, val in enumerate(self.registers):
            # Hex ve Decimal olarak göster
            print(f"R{i}: {val} (Hex: {hex(val)})")


class DataMemory:
    def __init__(self, size_bytes=512):
        # Bellek byte adreslenebilir ama biz word (2 byte) olarak işlem yapacağız kolaylık için.
        # 512 Byte = 256 Word (16-bit)
        self.size_words = size_bytes // 2
        self.memory = [0] * self.size_words

    def read_word(self, address):
        """Verilen adresten (byte adresi) bir kelime (16-bit) okur."""
        # Byte adresini word indeksine çevir (2'ye böl)
        index = address // 2
        if 0 <= index < self.size_words:
            return self.memory[index]
        else:
            print(f"HATA: Bellek okuma hatası! Adres: {address}")
            return 0

    def write_word(self, address, value):
        """Verilen adrese (byte adresi) bir kelime yazar."""
        index = address // 2
        if 0 <= index < self.size_words:
            self.memory[index] = value & 0xFFFF
        else:
            print(f"HATA: Bellek yazma hatası! Adres: {address}")

    def dump(self):
        """Sıfır olmayan bellek bölgelerini yazdırır."""
        print("\n[Data Memory - Non-Zero Content]")
        empty = True
        for i, val in enumerate(self.memory):
            if val != 0:
                print(f"Address {i*2}: {val}")
                empty = False
        if empty:
            print("(Bellek Boş)")
