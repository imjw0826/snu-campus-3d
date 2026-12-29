// Our own small stories. People, menus and lost things here are made up.
//
// Steps:
//   say     [[who, line] …]                     subtitles; the walk goes on meanwhile
//   go      { at, name, text, pace?, spare? }    reach a door; `pace` (m/s) turns the length of the way into a time limit
//   choose  { who, text, options: [{ label, note, set }] }   what is picked is kept in the run
//   collect { around, names, text }             pick up things lying about
//   greet   { kind, count, text, unique }       say hello to animals (told by the animal feature)
//   seats   { text }                            find a free seat before someone else does
export const STORIES = [
  {
    id: 'first-class', title: '첫 강의는 9시', at: [-531, -951], where: '정문', length: '약 3분',
    about: '첫날부터 늦을 수는 없습니다. 정문에서 83동까지, 9시 종이 울리기 전에 들어가세요.',
    steps: [
      { say: [['선배', '새내기죠? 첫 강의면 83동이에요. 사회대 옆 건물.'], ['선배', '걸어가면 늦어요. 뛰세요!']] },
      { go: { at: '83', name: '83동 강의실', text: '9시 전에 83동으로 가세요', pace: 5, spare: 20 } },
      { say: [['나', '세이프… 출석 부르기 직전이다.'], ['교수님', '오늘은 첫날이니 일찍 마치겠습니다.']] },
    ],
    late: '종이 울렸습니다. 뒷문이 조용히 닫힙니다.', done: '강의는 15분 만에 끝났습니다. 뛴 시간이 더 길었습니다.',
  },
  {
    id: 'lunch', title: '오늘 학식 뭐 먹지', at: '63', where: '학생회관 앞', length: '약 3분',
    about: '점심시간 10분 전. 메뉴를 고르고, 줄이 길어지기 전에 도착해야 합니다.',
    steps: [
      { say: [['친구', '배고프다. 메뉴 세 개 중에 골라. 난 다 좋아.'], ['나', "'다 좋아'가 제일 어려운데."]] },
      { choose: { who: '친구', text: '어디로 갈까?', options: [
        { label: '자하연식당', note: '돈가스. 가깝지만 줄이 빨리 붑니다', set: { at: '109', name: '자하연식당', pace: 4.8, spare: 8, taste: '돈가스는 바삭했고, 연못 자리는 이미 없었습니다.' } },
        { label: '제4식당 (서당골)', note: '제육덮밥. 언덕을 하나 넘습니다', set: { at: '76', name: '제4식당', pace: 4.7, spare: 12, taste: '언덕을 넘어온 제육덮밥은 두 배로 맛있습니다.' } },
        { label: '제3식당 (전망대)', note: '카레. 멀고 높지만 한산합니다', set: { at: '75-1', name: '제3식당', pace: 4.7, spare: 15, taste: '카레를 먹으며 온 길을 내려다봅니다. 걸어온 보람이 있습니다.' } }] } },
      { go: { pick: true, text: '줄이 길어지기 전에 도착하세요' } },
      { say: [['친구', '딱 맞춰 왔네. 우리 뒤로 서른 명이야.']] },
    ],
    late: '줄이 건물을 한 바퀴 감았습니다. 오늘 점심은 삼각김밥입니다.', done: '잘 먹었습니다. 오후 수업이 졸릴 예정입니다.',
  },
  {
    id: 'seat', title: '도서관 자리 맡기', at: '62', where: '중앙도서관 앞', length: '약 4분',
    about: '시험 일주일 전 관정관. 빈자리를 찾아 앉고, 커피를 사서 자리가 사라지기 전에 돌아오세요.',
    steps: [
      { say: [['나', '시험 일주일 전인데 벌써 사람이 이렇게 많다고?']] },
      { go: { at: '62-1', name: '관정관', text: '관정관으로 가세요' } },
      { seats: { text: '빈자리가 나면 바로 누르세요' } },
      { say: [['나', '됐다. 책 펴 놓고 커피만 얼른 사 오자.'], ['안내 방송', '자리를 오래 비우면 다른 분께 양보됩니다.']] },
      { go: { at: [-172, -309], name: '자하연 카페', text: '자하연 옆 카페에서 커피를 사세요', pace: 4.2, spare: 20 } },
      { say: [['카페 직원', '뜨거우니까 조심하세요. 뛰지 마시고요.'], ['나', '(뛴다)']] },
      { go: { at: '62-1', name: '관정관', text: '자리가 사라지기 전에 돌아가세요', pace: 4.2, spare: 20 } },
    ],
    late: '돌아와 보니 다른 사람의 텀블러가 놓여 있습니다.', done: '자리도 커피도 지켰습니다. 이제 공부만 하면 됩니다.',
  },
  {
    id: 'magpie', title: '까치가 물어 간 학생증', at: [-196, -318], where: '자하연', length: '약 2분',
    about: '벤치에 둔 필통을 까치가 뒤졌습니다. 반짝이는 것은 모두 물고 갔습니다.',
    steps: [
      { say: [['나', '잠깐 한눈판 사이에… 야! 그거 내 학생증이야!'], ['까치', '깍!']], call: 'magpie' },
      { collect: { around: [-196, -318], reach: 58, names: ['동전 지갑', '은색 볼펜', '열쇠고리', '이어폰', '학생증'], text: '까치가 흘린 물건을 찾으세요' } },
      { say: [['나', '학생증에 부리 자국이 났다.'], ['까치', '깍깍.']] },
    ],
    done: '다 찾았습니다. 까치는 아직 볼펜을 아쉬워합니다.',
  },
  {
    id: 'cats', title: '고양이 안부 묻기', at: [74, -34], where: '버들골', length: '약 6분', needs: 'cat',
    about: '동아리 선배가 부탁했습니다. 캠퍼스 고양이 세 마리에게 인사하고 잘 지내는지 봐 주세요.',
    steps: [
      { say: [['선배', '비가 온 다음 날이라 걱정돼서. 고양이 세 마리만 보고 와 줘.'], ['선배', '뛰어가면 도망가. 천천히 다가가서 쓰다듬으면 돼.']] },
      { greet: { kind: 'cat', count: 3, unique: true, text: '서로 다른 고양이에게 인사하세요' } },
      { say: [['선배', '다들 잘 있구나. 고마워. 너 고양이털 엄청 묻었다.']] },
    ],
    done: '셋 다 건강합니다. 바람막이는 세탁이 필요합니다.',
  },
];
