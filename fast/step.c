/* The two slow parts of the net in people.py: what the neurons say, and one step of learning. The same sums as there,
   but a digit is looked up instead of multiplied with 239 zeros. People.py uses it if it finds the compiled file.

   Windows:  zig cc -O3 -march=native -fno-math-errno -shared -o step.dll step.c
   Linux:    gcc -O3 -march=native -fno-math-errno -shared -fPIC -o step.so step.c */
#include <stdint.h>

#ifdef _WIN32
#define API __declspec(dllexport)
#else
#define API
#endif
enum { N = 256 };

/* x: n rows of `sees` digits, -1 for an empty place. h: n x 256, z: n x 10 */
API void say(int n, int sees, const int8_t *x, const float *W, const float *b, const float *O, const float *c, float *h, float *z) {
  for (int i = 0; i < n; i++) {
    float *restrict a = h + i * N, *restrict r = z + i * 10;
    for (int j = 0; j < N; j++) a[j] = b[j];
    for (int s = 0; s < sees; s++) {
      int d = x[i * sees + s];
      if (d < 0) continue;
      const float *restrict w = W + (s * 10 + d) * N;
      for (int j = 0; j < N; j++) a[j] += w[j];
    }
    for (int j = 0; j < N; j++) a[j] = a[j] > 0 ? a[j] : 0;
    for (int k = 0; k < 10; k++) r[k] = c[k];
    for (int j = 0; j < N; j++) if (a[j] > 0) for (int k = 0; k < 10; k++) r[k] += a[j] * O[j * 10 + k];
  }
}

static void adam(int n, float *restrict p, float *restrict m, float *restrict v, const float *restrict g, float k) {
  for (int i = 0; i < n; i++) {
    m[i] += .1f * (g[i] - m[i]);
    v[i] += .001f * (g[i] * g[i] - v[i]);
    p[i] -= k * m[i] / (__builtin_sqrtf(v[i]) + 1e-8f);
  }
}

/* d: n x 10, the slope at the outputs. g: room for the slopes, as big as all weights together */
API void learn(int n, int sees, const int8_t *x, const float *h, const float *d, float *W, float *b, float *O, float *c, float **m, float **v, float *g, float k) {
  int big = sees * 10 * N;
  float *gW = g, *restrict gb = g + big, *restrict gO = gb + N, *restrict gc = gO + N * 10;
  for (int i = 0; i < big + N + N * 10 + 10; i++) g[i] = 0;
  for (int i = 0; i < n; i++) {
    const float *restrict a = h + i * N, *restrict e = d + i * 10;
    float back[N];
    for (int j = 0; j < N; j++) {
      float t = 0;
      if (a[j] > 0) for (int q = 0; q < 10; q++) { t += e[q] * O[j * 10 + q]; gO[j * 10 + q] += a[j] * e[q]; }
      back[j] = t;
    }
    for (int j = 0; j < N; j++) gb[j] += back[j];
    for (int q = 0; q < 10; q++) gc[q] += e[q];
    for (int s = 0; s < sees; s++) {
      int u = x[i * sees + s];
      if (u < 0) continue;
      float *restrict w = gW + (s * 10 + u) * N;
      for (int j = 0; j < N; j++) w[j] += back[j];
    }
  }
  adam(big, W, m[0], v[0], gW, k); adam(N, b, m[1], v[1], gb, k); adam(N * 10, O, m[2], v[2], gO, k); adam(10, c, m[3], v[3], gc, k);
}
