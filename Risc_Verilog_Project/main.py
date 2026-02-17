# main.py
import assembler
from cpu import CPU


def main():
    print("--- 16-Bit RISC Simülatörü v1.0 ---")

    # 1. Kaynak Dosyayı Derle (Assemble)
    try:
        source_file = "program.asm"
        machine_code = assembler.assemble(source_file)
        print(f"'{source_file}' başarıyla derlendi.")
    except Exception as e:
        print(f"Derleme Hatası: {e}")
        return

    # 2. İşlemciyi Başlat
    cpu = CPU()
    cpu.load_program(machine_code)

    # 3. Simülasyon Döngüsü (Örn: 10 Cycle çalıştıralım)
    print("\n--- Simülasyon Başlıyor ---")

    # Program bitene veya belirli bir süre geçene kadar çalıştır
    # Basitlik için 10 adım çalıştıralım (Döngü komutu varsa sonsuza gitmesin diye)
    for i in range(12):
        cpu.run_single_cycle()

    print("\n--- Simülasyon Bitti ---")

    # 4. Son Durumu Göster
    cpu.registers.dump()
    cpu.data_memory.dump()


if __name__ == "__main__":
    main()
