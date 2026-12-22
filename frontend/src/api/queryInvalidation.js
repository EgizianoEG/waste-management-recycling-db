export async function invalidateAppData(queryClient) {
  await queryClient.invalidateQueries({
    predicate: (query) => query.queryKey[0] !== 'report-catalog',
    refetchType: 'active',
  });
}
