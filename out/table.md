| # | Title | Expected | Model | Verdict |
|---|---|---|---|---|
| 0 | haskell vector 0 (MutateCounterOver1) | SequenceNumberTooFarAhead | 8:CounterOverIncremented | agree |
| 1 | haskell vector 1 (MutateColdKey) | InvalidSignature | 2:InvalidSignature | agree |
| 2 | haskell vector 2 (MutateKESKey) | InvalidKesSignature | 3:InvalidKesSignature | agree |
| 3 | haskell vector 3 (MutateCounterUnder) | SequenceNumberTooSmall | 8:CounterTooSmall | agree |
| 4 | haskell vector 4 (NoMutation) | pass | pass | agree |
| 5 | haskell vector 5 (MutateColdKey) | InvalidSignature | 2:InvalidSignature | agree |
| 6 | haskell vector 6 (MutateCounterOver1) | SequenceNumberTooFarAhead | 8:CounterOverIncremented | agree |
| 7 | haskell vector 8 (NoMutation) | pass | pass | agree |
| 8 | haskell vector 9 (NoMutation) | pass | pass | agree |
| 9 | haskell vector 10 (NoMutation) | pass | pass | agree |
| 10 | haskell vector 11 (MutateCounterOver1) | SequenceNumberTooFarAhead | 8:CounterOverIncremented | agree |
| 11 | haskell vector 12 (MutateKESPeriodBefore) | Expired | 1:KESAfterEnd; 3:InvalidKesSignature | agree+extra |
| 12 | haskell vector 13 (NoMutation) | pass | pass | agree |
| 13 | haskell vector 14 (MutateColdKey) | InvalidSignature | 2:InvalidSignature | agree |
| 14 | haskell vector 15 (MutateKESPeriodBefore) | Expired | 1:KESAfterEnd; 3:InvalidKesSignature | agree+extra |
| 15 | haskell vector 16 (MutateKESPeriodBefore) | Expired | 1:KESAfterEnd; 3:InvalidKesSignature | agree+extra |
| 16 | haskell vector 17 (NoMutation) | pass | pass | agree |
| 17 | haskell vector 18 (MutateCounterUnder) | SequenceNumberTooSmall | 8:CounterTooSmall | agree |
| 18 | haskell vector 19 (MutateCounterOver1) | SequenceNumberTooFarAhead | 8:CounterOverIncremented | agree |
| 19 | haskell vector 20 (NoMutation) | pass | pass | agree |
| 20 | haskell vector 21 (NoMutation) | pass | pass | agree |
| 21 | haskell vector 22 (NoMutation) | pass | pass | agree |
| 22 | haskell vector 23 (NoMutation) | pass | pass | agree |
| 23 | haskell vector 24 (NoMutation) | pass | pass | agree |
| 24 | haskell vector 25 (MutateCounterOver1) | SequenceNumberTooFarAhead | 8:CounterOverIncremented | agree |
| 25 | haskell vector 26 (MutateCounterOver1) | SequenceNumberTooFarAhead | 8:CounterOverIncremented | agree |
| 26 | haskell vector 27 (MutateCounterOver1) | SequenceNumberTooFarAhead | 8:CounterOverIncremented | agree |
| 27 | haskell vector 28 (NoMutation) | pass | pass | agree |
| 28 | haskell vector 29 (MutateColdKey) | InvalidSignature | 2:InvalidSignature | agree |
| 29 | haskell vector 30 (NoMutation) | pass | pass | agree |
| 30 | haskell vector 31 (MutateKESPeriodBefore) | Expired | 1:KESAfterEnd; 3:InvalidKesSignature | agree+extra |
| 31 | haskell vector 32 (MutateKESPeriodBefore) | Expired | 1:KESAfterEnd; 3:InvalidKesSignature | agree+extra |
| 32 | haskell vector 33 (MutateKESKey) | InvalidKesSignature | 3:InvalidKesSignature | agree |
| 33 | haskell vector 34 (NoMutation) | pass | pass | agree |
| 34 | haskell vector 35 (NoMutation) | pass | pass | agree |
| 35 | haskell vector 36 (NoMutation) | pass | pass | agree |
| 36 | haskell vector 37 (MutateKESPeriodBefore) | Expired | 1:KESAfterEnd; 3:InvalidKesSignature | agree+extra |
| 37 | haskell vector 38 (MutateCounterUnder) | SequenceNumberTooSmall | 8:CounterTooSmall | agree |
| 38 | haskell vector 39 (NoMutation) | pass | pass | agree |
| 39 | haskell vector 40 (MutateCounterUnder) | SequenceNumberTooSmall | 8:CounterTooSmall | agree |
| 40 | haskell vector 41 (MutateKESPeriod) | StartsInTheFuture | 1:KESBeforeStart | agree |
| 41 | haskell vector 42 (MutateKESKey) | InvalidKesSignature | 3:InvalidKesSignature | agree |
| 42 | haskell vector 43 (MutateKESPeriodBefore) | Expired | 1:KESAfterEnd; 3:InvalidKesSignature | agree+extra |
| 43 | haskell vector 44 (NoMutation) | pass | pass | agree |
| 44 | haskell vector 45 (NoMutation) | pass | pass | agree |
| 45 | haskell vector 46 (NoMutation) | pass | pass | agree |
| 46 | haskell vector 47 (MutateKESKey) | InvalidKesSignature | 3:InvalidKesSignature | agree |
| 47 | haskell vector 48 (MutateKESPeriodBefore) | Expired | 1:KESAfterEnd; 3:InvalidKesSignature | agree+extra |
| 48 | haskell vector 49 (MutateCounterUnder) | SequenceNumberTooSmall | 8:CounterTooSmall | agree |
| 49 | haskell vector 50 (NoMutation) | pass | pass | agree |
| 50 | haskell vector 51 (MutateKESKey) | InvalidKesSignature | 3:InvalidKesSignature | agree |
| 51 | haskell vector 52 (MutateKESPeriod) | StartsInTheFuture | 1:KESBeforeStart | agree |
| 52 | haskell vector 53 (NoMutation) | pass | pass | agree |
| 53 | haskell vector 54 (MutateKESPeriodBefore) | Expired | 1:KESAfterEnd; 3:InvalidKesSignature | agree+extra |
| 54 | haskell vector 55 (NoMutation) | pass | pass | agree |
| 55 | haskell vector 56 (NoMutation) | pass | pass | agree |
| 56 | haskell vector 57 (NoMutation) | pass | pass | agree |
| 57 | haskell vector 58 (NoMutation) | pass | pass | agree |
| 58 | haskell vector 59 (MutateColdKey) | InvalidSignature | 2:InvalidSignature | agree |
| 59 | haskell vector 60 (MutateCounterUnder) | SequenceNumberTooSmall | 8:CounterTooSmall | agree |
| 60 | haskell vector 61 (MutateKESPeriodBefore) | Expired | 1:KESAfterEnd; 3:InvalidKesSignature | agree+extra |
| 61 | haskell vector 62 (NoMutation) | pass | pass | agree |
| 62 | haskell vector 63 (MutateCounterOver1) | SequenceNumberTooFarAhead | 8:CounterOverIncremented | agree |
| 63 | haskell vector 64 (MutateCounterUnder) | SequenceNumberTooSmall | 8:CounterTooSmall | agree |
| 64 | haskell vector 65 (MutateCounterUnder) | SequenceNumberTooSmall | 8:CounterTooSmall | agree |
| 65 | haskell vector 66 (NoMutation) | pass | pass | agree |
| 66 | haskell vector 67 (MutateColdKey) | InvalidSignature | 2:InvalidSignature | agree |
| 67 | haskell vector 68 (MutateColdKey) | InvalidSignature | 2:InvalidSignature | agree |
| 68 | haskell vector 69 (NoMutation) | pass | pass | agree |
| 69 | haskell vector 70 (MutateCounterUnder) | SequenceNumberTooSmall | 8:CounterTooSmall | agree |
| 70 | haskell vector 71 (NoMutation) | pass | pass | agree |
| 71 | haskell vector 72 (NoMutation) | pass | pass | agree |
| 72 | haskell vector 73 (MutateColdKey) | InvalidSignature | 2:InvalidSignature | agree |
| 73 | haskell vector 74 (MutateColdKey) | InvalidSignature | 2:InvalidSignature | agree |
| 74 | haskell vector 75 (NoMutation) | pass | pass | agree |
| 75 | haskell vector 76 (NoMutation) | pass | pass | agree |
| 76 | haskell vector 77 (MutateKESPeriodBefore) | InsufficientLeaderStake | 1:KESAfterEnd; 3:InvalidKesSignature; 7:VRFLeaderValueTooBig | agree+extra |
| 77 | haskell vector 78 (MutateKESKey) | InvalidKesSignature | 3:InvalidKesSignature | agree |
| 78 | haskell vector 79 (MutateCounterUnder) | SequenceNumberTooSmall | 8:CounterTooSmall | agree |
| 79 | haskell vector 80 (MutateKESPeriodBefore) | Expired | 1:KESAfterEnd; 3:InvalidKesSignature | agree+extra |
| 80 | haskell vector 81 (NoMutation) | pass | pass | agree |
| 81 | haskell vector 82 (MutateKESPeriodBefore) | Expired | 1:KESAfterEnd; 3:InvalidKesSignature | agree+extra |
| 82 | haskell vector 83 (NoMutation) | pass | pass | agree |
| 83 | haskell vector 84 (NoMutation) | pass | pass | agree |
| 84 | haskell vector 85 (MutateCounterUnder) | SequenceNumberTooSmall | 8:CounterTooSmall | agree |
| 85 | haskell vector 86 (MutateKESKey) | InvalidKesSignature | 3:InvalidKesSignature | agree |
| 86 | haskell vector 87 (MutateColdKey) | InvalidSignature | 2:InvalidSignature | agree |
| 87 | haskell vector 88 (MutateKESKey) | InvalidKesSignature | 3:InvalidKesSignature | agree |
| 88 | haskell vector 89 (NoMutation) | pass | pass | agree |
| 89 | haskell vector 90 (NoMutation) | pass | pass | agree |
| 90 | haskell vector 91 (MutateColdKey) | InvalidSignature | 2:InvalidSignature | agree |
| 91 | haskell vector 92 (NoMutation) | pass | pass | agree |
| 92 | haskell vector 93 (NoMutation) | pass | pass | agree |
| 93 | haskell vector 94 (MutateKESKey) | InvalidKesSignature | 3:InvalidKesSignature | agree |
| 94 | haskell vector 95 (MutateKESKey) | InvalidKesSignature | 3:InvalidKesSignature | agree |
| 95 | haskell vector 96 (NoMutation) | pass | pass | agree |
| 96 | haskell vector 97 (NoMutation) | pass | pass | agree |
| 97 | haskell vector 98 (MutateKESPeriodBefore) | Expired | 1:KESAfterEnd; 3:InvalidKesSignature | agree+extra |
| 98 | haskell vector 99 (MutateCounterOver1) | SequenceNumberTooFarAhead | 8:CounterOverIncremented | agree |
| 99 | ledger has no entry for the issuing pool | UnknownPool | 4:VRFKeyUnknown | agree |
| 100 | registered VRF key hash differs from the header's declared VRF key | KnownLeaderVrf | 5:VRFKeyWrongVRFKey | agree |
| 101 | operational certificate signature has wrong byte length | expected exactly 64 bytes, got 63 | 0:DecodeError | agree |
| 102 | VRF proof: declared proof hash has wrong byte length | VrfProof(TryFromSliceError) | 3:InvalidKesSignature; 6:VRFKeyBadProof; 7:VRFLeaderValueTooBig | agree+extra |
| 103 | VRF proof: gamma point not on curve | VrfProof(MalformedProof | 3:InvalidKesSignature; 6:VRFKeyBadProof | agree+extra |
| 104 | VRF proof: c/s response bytes scrambled | VrfProof(InvalidProof | 3:InvalidKesSignature; 6:VRFKeyBadProof | agree+extra |
| 105 | VRF proof: declared hash disagrees with computed hash | VrfProof(ProofMismatch | 3:InvalidKesSignature; 6:VRFKeyBadProof; 7:VRFLeaderValueTooBig | agree+extra |
| 106 | ledger returns an error from get_pool | PoolError | no-ledger-view | agree |
