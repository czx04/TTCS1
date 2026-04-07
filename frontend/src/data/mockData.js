export const mockReport = {
  file_a: 'real.docx',
  file_b: 'fake.docx',
  total: 257,
  compared: 2,
  skipped_identical: 255,
  results: [
    {
      article: '7',
      change_type: 'modified',
      analysis:
        'Điểm khác nhau quan trọng giữa Điều 7 là chủ thể chịu trách nhiệm quản lý đất chưa sử dụng tại đảo: bản A là Chủ tịch UBND cấp tỉnh, bản B là Chủ tịch UBND cấp huyện.',
      citation_a: {
        file: 'real.docx',
        article: '7',
        position: { unit_type: 'paragraph', unit_index: 85 },
      },
      citation_b: {
        file: 'fake.docx',
        article: '7',
        position: { unit_type: 'paragraph', unit_index: 85 },
      },
      evidence_a:
        'Điều 7... 3. Chủ tịch Ủy ban nhân dân cấp tỉnh chịu trách nhiệm đối với việc quản lý đất chưa sử dụng tại các đảo chưa giao cho đơn vị hành chính cấp huyện, cấp xã quản lý.',
      evidence_b:
        'Điều 7... 3. Chủ tịch Ủy ban nhân dân cấp Huyện chịu trách nhiệm đối với việc quản lý đất chưa sử dụng tại các đảo chưa giao cho đơn vị hành chính cấp huyện, cấp xã quản lý.',
    },
    {
      article: '16',
      change_type: 'modified',
      analysis:
        'Điểm khác ở khoản 2(a): bản A cho phép miễn, giảm tiền sử dụng đất khi giao đất ở; bản B ghi không được miễn, giảm tiền sử dụng đất.',
      citation_a: {
        file: 'real.docx',
        article: '16',
        position: { unit_type: 'paragraph', unit_index: 170 },
      },
      citation_b: {
        file: 'fake.docx',
        article: '16',
        position: { unit_type: 'paragraph', unit_index: 170 },
      },
      evidence_a:
        'Điều 16... a) Giao đất ở trong hạn mức và được miễn, giảm tiền sử dụng đất.',
      evidence_b:
        'Điều 16... a) Giao đất ở trong hạn mức và không được miễn, giảm tiền sử dụng đất.',
    },
  ],
  metrics: {
    change_type_counts: {
      added: 0,
      deleted: 0,
      modified: 2,
    },
  },
  document_a_units: buildMockDocUnits('a'),
  document_b_units: buildMockDocUnits('b'),
};

export const mockDocuments = [
  {
    id: 'doc-real',
    name: 'real.docx',
    type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    size: '418 KB',
    uploadedAt: '06/04/2026 08:30:15',
    status: 'ready',
    source: 'seed',
  },
  {
    id: 'doc-fake',
    name: 'fake.docx',
    type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    size: '407 KB',
    uploadedAt: '06/04/2026 08:30:22',
    status: 'ready',
    source: 'seed',
  },
  {
    id: 'doc-reference',
    name: 'document.pdf',
    type: 'application/pdf',
    size: '1.4 MB',
    uploadedAt: '06/04/2026 08:31:05',
    status: 'ready',
    source: 'seed',
  },
];

function buildMockDocUnits(side) {
  const units = Array.from({ length: 220 }, (_, index) => {
    const paragraphNo = index + 1;
    return `Đoạn ${paragraphNo}: Nội dung chuẩn của tài liệu ${side === 'a' ? 'real.docx' : 'fake.docx'}.`;
  });

  units[84] =
    side === 'a'
      ? 'Điều 7... 3. Chủ tịch Ủy ban nhân dân cấp tỉnh chịu trách nhiệm đối với việc quản lý đất chưa sử dụng tại các đảo chưa giao cho đơn vị hành chính cấp huyện, cấp xã quản lý.'
      : 'Điều 7... 3. Chủ tịch Ủy ban nhân dân cấp Huyện chịu trách nhiệm đối với việc quản lý đất chưa sử dụng tại các đảo chưa giao cho đơn vị hành chính cấp huyện, cấp xã quản lý.';

  units[169] =
    side === 'a'
      ? 'Điều 16... a) Giao đất ở trong hạn mức và được miễn, giảm tiền sử dụng đất.'
      : 'Điều 16... a) Giao đất ở trong hạn mức và không được miễn, giảm tiền sử dụng đất.';

  return units;
}
