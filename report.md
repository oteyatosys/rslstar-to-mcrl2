# Report outline

*Translating RSL\* Railway Models to mCRL2*.

1. Introduction
2. Background
   - 2.1 RSL* transition systems
   - 2.2 mCRL2
3. The railway specifications
4. Translating the unfolded uncontrolled specification
   - 4.1 Scheme, types and values
   - 4.2 State and initial state
   - 4.3 Transition rules
   - 4.4 Preserving the subtype
   - 4.5 Translating the assertion
   - 4.6 Verification
5. Translating the controlled guards
6. Translating the specifications before unfolding
   - 6.1 Generic variables and the initial state
   - 6.2 Quantified rules
   - 6.3 The assertion
   - 6.4 The quantified guard
   - 6.5 Letting mCRL2 perform the unfolding
7. Results
8. Translation challenges and limitations
9. Conclusion and outlook

References

Appendix

- A. Complete mCRL2 translations
- B. Property file and reproduction script



- - -


For the report, find and present alternative ways to write the security property. At the moment it is written as an observation branch that checks a boolean expression. Another approach is to just store the position (or variables) at a certain state and then use that in the formula. There might be other alternatives. 

Find an alternative idomatic way to define a model in mCRL2.
