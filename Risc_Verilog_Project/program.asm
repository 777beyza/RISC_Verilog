# 7. Jump ve Subroutine
# jal ve jr ile fonksiyon çağrısı
addi R1, R0, 10     # R1 = 10
jal Func            # Jump to Func, R7 = return address
sw R1, 20(R0)       # Mem[20] = 15 (after return)
j End
Func:
addi R1, R1, 5      # R1 = 15
jr R7               # Return
End:
