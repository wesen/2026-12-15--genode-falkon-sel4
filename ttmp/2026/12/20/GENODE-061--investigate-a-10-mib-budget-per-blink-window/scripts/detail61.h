// Diagnostic for a local Blink document. Use Blink's own main-thread roots.
// Light dumps avoid the additional direct-map scratch array in DumpStats.
#include "third_party/blink/renderer/platform/wtf/allocator/partitions.h"
#include "base/allocator/partition_allocator/src/partition_alloc/partition_stats.h"
#include "v8/include/v8-cppgc.h"
#include "v8/include/cppgc/heap-statistics.h"

extern "C" void pa61(const char*, const char*, size_t, size_t, size_t, size_t,
                     size_t, size_t, size_t, size_t, size_t);
extern "C" void vm61(const char*, size_t, size_t, size_t);

namespace {
struct Dump61 final : partition_alloc::PartitionStatsDumper {
  const char* phase;
  explicit Dump61(const char* p) : phase(p) {}
  void PartitionDumpTotals(const char* name,
                           const partition_alloc::PartitionMemoryStats* s) override {
    pa61(phase, name, s->total_mmapped_bytes, s->total_committed_bytes,
         s->total_allocated_bytes, s->max_allocated_bytes, s->total_active_bytes,
         s->total_resident_bytes, s->total_decommittable_bytes,
         s->total_discardable_bytes, s->total_active_count);
  }
  void PartitionsDumpBucketStats(const char*,
      const partition_alloc::PartitionBucketMemoryStats*) override {}
};

void partitions61(const char* tag) {
  Dump61 sink(tag);
  WTF::Partitions::DumpMemoryStats(true, &sink);
}

void spaces61(v8::Isolate* isolate) {
  if (auto* heap = isolate->GetCppHeap()) {
    auto info = heap->CollectStatistics(cppgc::HeapStatistics::DetailLevel::kBrief);
    vm61("cppgc", info.used_size_bytes, info.committed_size_bytes,
         info.resident_size_bytes);
  }
  for (size_t i = 0; i < isolate->NumberOfHeapSpaces(); ++i) {
    v8::HeapSpaceStatistics space;
    if (isolate->GetHeapSpaceStatistics(&space, i))
      vm61(space.space_name(), space.space_used_size(), space.space_size(),
           space.physical_space_size());
  }
}
}
