import math

def external_sort_cost(br, M, bb=1):
    logarithmic_base = math.floor(M / bb) - 1
    if logarithmic_base <= 1:
        logarithmic_base = 2
    logaritm = math.ceil(math.log(br / M, logarithmic_base))
    logaritm = max(logaritm, 0)
    block_transfer_num = br * (2 * logaritm + 1)
    return block_transfer_num