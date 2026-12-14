import Lean

/- GOLD-02 draft. Pure arithmetic, not a Bitcoin consensus formalization.
   Requires actual kernel compilation and axiom inspection before qualification. -/
namespace Golditree

theorem activation_fixed (H j : Nat) (lo : 1 ≤ j) (hi : j ≤ 13) :
    max (H + (j + 1) * 2016) (H + 26 * 2016) = H + 26 * 2016 := by
  omega

theorem grace_bounds (j : Nat) (lo : 1 ≤ j) (hi : j ≤ 13) :
    26208 ≤ (26 - j) * 2016 ∧ (26 - j) * 2016 ≤ 50400 := by
  omega

def prefixBytes (n : Nat) : Nat := if n ≤ 252 then 1 else 3

def payload : List Nat → Nat
  | [] => 0
  | n :: ns => n + payload ns

def prefixes : List Nat → Nat
  | [] => 0
  | n :: ns => prefixBytes n + prefixes ns

theorem single_item_bound (n : Nat) (h : n ≤ 520) :
    n ≤ 252 * prefixBytes n := by
  unfold prefixBytes
  split <;> omega

theorem partition_bound (xs : List Nat) (h : ∀ n ∈ xs, n ≤ 520) :
    payload xs ≤ 252 * prefixes xs := by
  induction xs with
  | nil => simp [payload, prefixes]
  | cons n ns ih =>
    have hn : n ≤ 520 := h n (by simp)
    have hns : ∀ k ∈ ns, k ≤ 520 := by
      intro k hk
      exact h k (by simp [hk])
    have h1 := single_item_bound n hn
    have h2 := ih hns
    simp only [payload, prefixes, Nat.mul_add]
    omega

theorem residue_deviation_numerator (k q r : Nat) (hr : r ≤ q) :
    r * ((k + 1) * q - (k*q + r)) +
      (q-r) * ((k*q + r) - k*q) = 2 * (r * (q-r)) := by
  have h1 : (k + 1) * q - (k*q+r) = q-r := by
    simp only [Nat.add_mul, Nat.one_mul]
    omega
  have h2 : (k*q+r) - k*q = r := by omega
  rw [h1, h2, Nat.mul_comm (q-r) r]
  omega

#print axioms activation_fixed
#print axioms grace_bounds
#print axioms single_item_bound
#print axioms partition_bound
#print axioms residue_deviation_numerator

end Golditree
