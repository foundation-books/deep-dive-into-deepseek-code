from fractions import Fraction as F

Matrix = tuple[tuple[F, ...], ...]


def normalize_columns(matrix: Matrix) -> Matrix:
    totals = tuple(sum(row[j] for row in matrix) for j in range(len(matrix[0])))
    return tuple(
        tuple(value / totals[j] for j, value in enumerate(row)) for row in matrix
    )


def normalize_rows(matrix: Matrix) -> Matrix:
    return tuple(tuple(value / sum(row) for value in row) for row in matrix)


def sinkhorn_step(matrix: Matrix) -> Matrix:
    return normalize_rows(normalize_columns(matrix))


m0 = ((F(1), F(3)), (F(1), F(1)))
after_columns_1 = normalize_columns(m0)
m1 = normalize_rows(after_columns_1)
after_columns_2 = normalize_columns(m1)
m2 = normalize_rows(after_columns_2)

assert after_columns_1 == ((F(1, 2), F(3, 4)), (F(1, 2), F(1, 4)))
assert m1 == ((F(2, 5), F(3, 5)), (F(2, 3), F(1, 3)))
assert after_columns_2 == ((F(3, 8), F(9, 14)), (F(5, 8), F(5, 14)))
assert m2 == ((F(7, 19), F(12, 19)), (F(7, 11), F(4, 11)))
assert tuple(map(sum, m2)) == (F(1), F(1))
column_sums = tuple(sum(row[j] for row in m2) for j in range(2))
assert column_sums == (F(210, 209), F(208, 209))

if __name__ == "__main__":
    matrix_text = "; ".join("(" + ", ".join(map(str, row)) + ")" for row in m2)
    column_text = ", ".join(map(str, column_sums))
    print(f"two-step matrix={matrix_text}; column sums=({column_text})")
