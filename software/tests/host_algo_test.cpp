// Host (PC) test of AS7343_Standalone/juice_algo.h. Driven by software/tests/test_onboard_algo.py.
// stdin:  n_cases, then per case: name nd nw ns, followed by nd+nw+ns lines of 12 raw counts.
// stdout: SELFTEST lines, then one CASE line per case with good mask, A[12] and the prediction.
#include <cstdio>
#include <vector>
#include "../../firmware/AS7343_Standalone/juice_algo.h"

int main() {
  JuiceResult r;
  for (int t = 0; t < N_SELFTEST; t++)
    printf("SELFTEST %s %s\n", SELFTEST[t].name, juiceSelfTestOne(t, r) ? "PASS" : "FAIL");
  int n = 0;
  if (scanf("%d", &n) != 1) return 1;
  for (int c = 0; c < n; c++) {
    char name[128]; int nd, nw, ns;
    if (scanf("%127s %d %d %d", name, &nd, &nw, &ns) != 4) return 2;
    std::vector<uint16_t> d(nd * N_CH), w(nw * N_CH), s(ns * N_CH);
    for (auto *v : {&d, &w, &s})
      for (auto &x : *v) { unsigned u; if (scanf("%u", &u) != 1) return 3; x = (uint16_t)u; }
    RefStats ref;
    juiceRefStats((const uint16_t (*)[N_CH])d.data(), nd, (const uint16_t (*)[N_CH])w.data(), nw, ref);
    double A[N_CH];
    uint16_t good = juiceAbsorbance((const uint16_t (*)[N_CH])s.data(), ns, ref, 0.95 * 60000.0, A);
    juicePredict(A, r);
    printf("CASE %s %u", name, good);
    for (int i = 0; i < N_CH; i++) printf(" %.17g", A[i]);
    printf(" %d %d %.17g %.17g %d %.17g\n", r.typeStatus, r.cls, r.angle, r.ratio, r.concStatus, r.conc);
  }
  return 0;
}
