#include <cstdio>
#include <cstdlib>

// Prints "<n> <n>": test 3 is `gen 4` and test 4 is `gen 20`.
int main(int argc, char *argv[]) {
  int n = std::atoi(argv[1]);
  std::printf("%d %d\n", n, n);
  return 0;
}
