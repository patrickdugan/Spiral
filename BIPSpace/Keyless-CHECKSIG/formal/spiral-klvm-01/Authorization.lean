import Lean

namespace SpiralKLVM01

-- These are semantic labels, not serialized transactions, keys or hashes.
-- The binding premise is restricted to the admissible checked execution.
structure Claim where
  network : Nat
  policy : Nat
  verifier : Nat
  claimId : Nat
  oldState : Nat
  nextState : Nat
  recipient : Nat
  amount : Nat
  fee : Nat
  deriving DecidableEq

structure Evidence where
  proofId : Nat
  claimed : Claim

def Certified (verify : Nat → Claim → Prop) (e : Evidence) : Prop :=
  verify e.proofId e.claimed

def Authorized (relation : Nat → Claim → Prop) (e : Evidence)
    (actual : Claim) : Prop :=
  relation e.proofId actual

-- A refinement theorem must prove both premises for the actual execution:
-- accepted proof provenance and equality of the certified semantic statement
-- with the complete actual statement. No global digest injectivity assumption.
theorem acceptedStatementSound (verify relation : Nat → Claim → Prop)
    (e : Evidence) (actual : Claim)
    (sound : ∀ p c, verify p c → relation p c)
    (checked : Certified verify e)
    (binding : e.claimed = actual) :
    Authorized relation e actual := by
  unfold Certified at checked
  unfold Authorized
  rw [← binding]
  exact sound _ _ checked

theorem acceptedRefinementSound (verify relation : Nat → Claim → Prop)
    (accept : Evidence → Claim → Prop)
    (proofSound : ∀ p c, verify p c → relation p c)
    (refineCheck : ∀ e actual, accept e actual →
      Certified verify e ∧ e.claimed = actual)
    (e : Evidence) (actual : Claim) (h : accept e actual) :
    Authorized relation e actual := by
  obtain ⟨hc,hb⟩ := refineCheck e actual h
  exact acceptedStatementSound verify relation e actual proofSound hc hb

-- Separate host approval from on-chain proof checking. A policy pin cannot
-- be promoted to application soundness without an additional premise.
theorem hostApprovalConditional (host : Claim → Prop)
    (relation : Claim → Prop) (approved actual : Claim)
    (hostSound : ∀ c, host c → relation c)
    (h : host approved) (binding : approved = actual) :
    relation actual := by
  rw [← binding]
  exact hostSound _ h

-- A fixed policy permits choices only inside its certified relation.
theorem certifiedRecipient (verify : Nat → Claim → Prop) (e : Evidence)
    (actual : Claim) (permit : Nat → Prop)
    (checked : Certified verify e)
    (policy : ∀ p c, verify p c → permit c.recipient)
    (binding : e.claimed = actual) :
    permit actual.recipient := by
  rw [← binding]
  exact policy _ _ checked

-- A chain frame describes a logical verifier boundary, including the
-- terminal logical boundary. It need not be a spendable output.
structure Frame where
  stage : Nat
  state : Nat
  amount : Nat
  proofContext : Nat
  policyContext : Nat

def StepOK (transition : Nat → Nat → Nat → Prop)
    (fee : Nat) (a b : Frame) : Prop :=
  transition a.stage a.state b.state ∧
  b.stage = a.stage + 1 ∧
  b.amount + fee = a.amount ∧
  b.proofContext = a.proofContext ∧
  b.policyContext = a.policyContext

inductive Chain (transition : Nat → Nat → Nat → Prop) (fee : Nat) :
    Frame → Frame → Nat → Prop where
  | nil (a : Frame) : Chain transition fee a a 0
  | cons {a b c n} : StepOK transition fee a b →
      Chain transition fee b c n → Chain transition fee a c (n+1)

theorem chainInvariants {transition : Nat → Nat → Nat → Prop} {fee : Nat}
    {a b : Frame} {n : Nat} (h : Chain transition fee a b n) :
    b.stage = a.stage + n ∧
    b.amount + n * fee = a.amount ∧
    b.proofContext = a.proofContext ∧
    b.policyContext = a.policyContext := by
  induction h with
  | nil a => simp
  | cons hs hc ih =>
    obtain ⟨_,hstage,hvalue,hproof,hpolicy⟩ := hs
    obtain ⟨istage,ivalue,iproof,ipolicy⟩ := ih
    refine ⟨?_,?_,iproof.trans hproof,ipolicy.trans hpolicy⟩
    · omega
    · rw [Nat.succ_mul]
      omega

theorem terminalLength {transition : Nat → Nat → Nat → Prop} {fee : Nat}
    {a b : Frame} {n terminal : Nat}
    (h : Chain transition fee a b n)
    (initial : a.stage = 0) (final : b.stage = terminal) :
    n = terminal := by
  have hs := (chainInvariants h).1
  omega

theorem terminalFeeConservation {transition : Nat → Nat → Nat → Prop} {fee : Nat}
    {a b : Frame} {n terminal : Nat}
    (h : Chain transition fee a b n)
    (initial : a.stage = 0) (final : b.stage = terminal) :
    b.amount + terminal * fee = a.amount := by
  have hn := terminalLength h initial final
  have hv := (chainInvariants h).2.1
  rw [hn] at hv
  exact hv

-- Claim uniqueness requires one shared authenticated history. This is a
-- separate invariant from uniqueness of individual reserve consumption.
def Consume (history : List Nat) (claimId : Nat) (next : List Nat) : Prop :=
  claimId ∉ history ∧ next = claimId :: history

theorem consumedClaimPresent {history next : List Nat} {id : Nat}
    (h : Consume history id next) : id ∈ next := by
  rw [h.2]
  simp

theorem consumedClaimCannotRepeat {history next later : List Nat} {id : Nat}
    (h : Consume history id next) : ¬ Consume next id later := by
  intro h2
  exact h2.1 (consumedClaimPresent h)

theorem consumptionPreservesHistory {history next : List Nat} {id earlier : Nat}
    (h : Consume history id next) (old : earlier ∈ history) : earlier ∈ next := by
  rw [h.2]
  exact List.mem_cons.mpr (Or.inr old)

end SpiralKLVM01

#print axioms SpiralKLVM01.acceptedStatementSound
#print axioms SpiralKLVM01.acceptedRefinementSound
#print axioms SpiralKLVM01.hostApprovalConditional
#print axioms SpiralKLVM01.certifiedRecipient
#print axioms SpiralKLVM01.chainInvariants
#print axioms SpiralKLVM01.terminalLength
#print axioms SpiralKLVM01.terminalFeeConservation
#print axioms SpiralKLVM01.consumedClaimPresent
#print axioms SpiralKLVM01.consumedClaimCannotRepeat
#print axioms SpiralKLVM01.consumptionPreservesHistory
