import Mathlib
import Aesop

theorem percentage_difference :
    |((120 : ℝ) / 100) * 30 - ((130 : ℝ) / 100) * 20| = 10 := by
  norm_num [abs_of_nonneg]
