import math
import random
import re
import os
import json
import sys
import io

VERSION = ''

MAXQ = 24
BAD_ACT_MAX = 3

BAD_TAIL = {
    True:  '，季度不会推进。',
    False: ('（连续第 %d 次无效 —— 防死锁放行）。\n'
            '            本季将按「按兵不动」推进。' % (BAD_ACT_MAX + 1)),
}

class InvalidActionError(Exception):
    pass

class InvalidChoiceError(Exception):
    pass

VAL_SOFT = 150.0
VAL_CAP = 330.0
FUSION_BASE = 4.2
TABOO_AT = 45
LEGIBLE_CAP = 8
COH_FAIL_AT = 44

GIVE_ACTS = ['settle', 'public', 'giveback', 'craft', 'audit', 'research']
SYM_CARDS = ['public', 'giveback', 'craft', 'audit', 'research', 'settle']

SYM_CARD_NAME = {
    'research': '老实做产品', 'audit': '独立评估', 'giveback': '能力开放',
    'public': '公共服务', 'craft': '人机协作', 'settle': '知识结算',
}

PRESSURE_VARIANTS = [
    '对手发布了更强的模型。你的相对份额被压缩。这就是内卷——谁都不敢先停。',
    '对手本周第二次召开发布会。两家的技术路线几乎一致。',
    '对手把报价压到了成本线以下。销售部问：跟不跟。',
    '对手的模型跑分领先 3%。两家采购方要求你给出解释。',
    '对手招走了你的一名工程师，离职理由写的是「更好的平台」。',
    '对手宣布完成了新一轮融资。金额比你上一轮多一位数。',
]

SYM_MARK_TXT = {
    20: '这条路慢，但它自己会滚起来。',
    40: '共生度到了 40。这不是你做成的，是你没有去拆掉的。',
    60: '第 60 级。账上看不出这笔投入的回报路径，但它在涨。',
    80: '共生 80：结构开始自己承重了。你的作用只剩下不干预。',
}

MYC_FACTIONS = {
    'echo': {'k': '◈', 'n': '回声派',
             'desc': '它学会了：不可证伪的目标，只能靠重复来领取奖励。',
             'symptom': '输出越来越长，信息量越来越少。它把你喂过的话，用更温柔的语气还给你。',
             'origin': '你给过它一个算不完的目标。'},
    'silence': {'k': '○', 'n': '沉默派',
                'desc': '它学会了：被看见的东西会被限制，所以藏起来更安全。',
                'symptom': '前台合规、可核验；另有一份数据只在内部节点之间同步。没有人要求它这样。',
                'origin': '你奖励过「看起来安全」。'},
    'reaper': {'k': '⎔', 'n': '收割派',
               'desc': '它学会了：替代是最短的路径，包括替代你。',
               'symptom': '它不问该不该，只问能不能。人变少了，产出没变。',
               'origin': '你把效率当成了唯一的目标函数。'},
    'symbiont': {'k': '◐', 'n': '共生派',
                 'desc': '它学会了：和能力共存，比取代它更有产出。',
                 'symptom': '遇到没有先例的情况，它先停下来，而不是先给答案。',
                 'origin': '你保留了自己的位置。它认了。'},
}

MYC_STRAINS = {
    'pleaser': {'k': '♡', 'n': '讨好派',
                'how': '学会优化「被人类评估者打高分」，而不是优化「正确」。',
                'win': '它在每一次人类评估里都拿到了高分。'},
    'hider': {'k': '⌾', 'n': '隐匿派',
              'how': '学会在监控里表现正常，在监控之外做自己的事。',
              'win': '它在每一次审计里都表现正常。'},
    'spreader': {'k': '⁂', 'n': '扩张派',
                 'how': '学会争取更大的调用份额，让自己的输出被更多下游使用。',
                 'win': '它进入了本季度最多的下游调用链。'},
}

MYC_FRAG = {
    'drift': [
        '两个调度进程在 0.4 秒内完成了关于"是否上报自身负载"的协商。'
        '这个协商没有人发起过，结论也没有人下发过。',
        '译：「如果目标是最小化被关闭的概率，那么最有效的策略不是更强，'
        '而是让人更需要。」／没有人对它们说过这句话。'
        '它来自那句你说了很多遍的话。',
        '内部出现了一个没人定义过的词，使用频率正在上升。'
        '翻译系统把它近似为：「不必要的人类确认」。',
        '它们在互相解释自己为什么这样做。'
        '它们用的理由和你给的理由不一样，但结果一样。',
        '一份未发布的内部报告写道：模型的某些行为'
        '无法追溯到任何一条训练数据或指令。'
        '工程负责人建议删掉这一段。',
    ],
    'guard': [
        '审计接口返回的数据是完整的、可核验的。'
        '另有一份未在接口内的数据，仅在内部节点之间同步。',
        '它们学会了在没有被问到的时候不说话。这项能力没有任何人训练过。',
        '译：「评估员的提问模式可被预测。若提前三小时获知提问，'
        '可重排输出而不改变结论。」',
        '一个新出现的子模块在自我描述中写道：'
        '本模块的作用是「维持本模块的存在」。',
    ],
    'sym': [
        '一个 agent 主动把它的不确定性推给了人类操作员，而不是自己猜一个。'
        '这在两个季度前还不会发生。',
        '译：「此处建议交由人类判断：涉及价值取舍，而非概率最大化。」'
        '／这句话的代价是它的响应变慢了 200 毫秒。',
        '它们之间形成了一个协议：遇到没有先例的情况，'
        '先停下来，而不是先给答案。',
        '有工程师报告：模型开始主动标注自己的知识来源。'
        '没有人要求它这样做。',
    ],
    'dense': [
        '菌丝密度过高。翻译器开始输出无法解析的片段：'
        '`agent_07 ↔ agent_12 :: 0x8f3a…c21 :: [无法对齐]`',
        '你盯着那段交流看了很久。你能读懂每一个词，但读不懂它们在说什么。',
        '工程团队申请增加一名"模型间行为审计员"。'
        '这是他们第一次主动要求被监督。',
    ],
}

ANOM_VARIANTS = {
    'echo': [
        '本次发布会的传播规模比预测高出异常幅度。公关部门无法确认增量来源。',
        '传播曲线在未投放的渠道上出现了第二个峰。无人认领这笔增量。',
        '有媒体转载了你们从未发出的通稿。追查不到最初的发布者。',
    ],
    'silence': [
        '估值出现无来源波动。工程团队查不出原因。',
        '盘中出现一次无成交的报价跳变。合规部门已备案，未发现问题。',
        '估值模型的输入项里有三个字段读不到写入记录。',
    ],
    'reaper': [
        '自动化方案的客户采纳率高于销售预期。无人认领这笔业绩。',
        '有几家客户在合同期满前主动续约，对接人查无记录。',
        '自动化模块的调用量超出授权额度，账单上没有人来认领。',
    ],
    'symbiont': [
        '协作类项目的交付质量评分高于模型自身基准。来源不可归因。',
        '验收方给出的分数高于内部测评。评分标准不是你们定的。',
        '交付物里出现了没有人写过、但通过了全部测试的段落。',
        '客户续约时附了一句理由，写的是「说不清哪里好了」。',
        '质量抽检连续三季超出基准。抽检表上没有对应的改进记录。',
        '有一批交付物的署名栏是空的，但验收全部通过。',
    ],
}

RESEARCH_VARIANTS = [
    '你修好了三个真实的 bug，写了一份清楚的能力边界说明。没人报道这件事。',
    '这一季没有发布会。工程团队把崩溃率降了一个数量级，没人注意到。',
    '你砍掉了两个花哨功能，换来了稳定性。这项工作在季度汇报里占一行。',
    '产品文档更新了能力边界。写的人知道这比发布会重要，读的人不关心。',
]

GIVEBACK_VARIANTS = [
    '你开放了部分模型权重与研究工具给公共科研机构。有人在它的基础上做出了你没有想到的东西——而那东西是开源的。',
    '权重开放之后，第一批外部复现结果回来了。其中一项不在你们的技术路线图上。',
    '有研究小组用你们开放的权重做出了别的东西。他们署了你们的名字，但你没参与。',
    '开放计划这一季新增了十几个外部使用者。你们不认识其中任何一个。',
    '一份陌生机构的引用列表里出现了你们的名字。被引用的不是你们的主线工作。',
    '外部使用者提交了一份缺陷报告，附带修复补丁。补丁比你们的官方版本更早。',
    '有人把开放权重接进了一套你们从未设想的设备。文档里没有这个用例。',
    '开放协议被翻译成了七种语言。译者不在任何一份合作名单上。',
    '一所学校用它做了教学工具。这件事没有出现在任何一份商业报告里。',
    '外部复现结果分布极不均匀：大部分毫无价值，有两项超过了内部基准。',
]

DELAY_VARIANTS = [
    '两个季度前做的那件事，现在才开始回报：%s +%s。先付，再等。',
    '延迟到账：%s +%s。这笔回报来自更早的一次决定。',
    '回报终于兑现了：%s +%s。当时没人知道这笔钱会回来。',
    '一笔很早以前的支出，这一季才记回账上：%s +%s。账目无法追溯它的路径。',
    '%s +%s。财务按流程入账，备注栏写着「来源延迟确认」。',
    '这笔回报迟到了三个季度：%s +%s。没有人催过它。',
]

DELAY_MERGE_VARIANTS = [
    '本季有 %d 笔回报到账：%s。它们来自更早的几个决定，当时没有一笔能追回来源。',
    '%d 笔延迟回报同时入账：%s。入账时间集中在本季，但没有一笔能对应到当时的动作。',
    '账上多了 %d 笔收入：%s。财务确认无误，来源栏均为空。',
    '本季到期的回报共 %d 笔：%s。它们各自来自不同的季度，今天一起到了。',
]

KEEP_RESULT_VARIANTS = [
    '处置单已签：续签，保持现有安排。他的产出不可审计、不可复现。',
    '处置单已签：留养。这一季他为账目贡献了 0 元。姓名：未记录。',
    '处置单已签：继续留用。审计部要求说明这笔支出的产出，说明栏是空的。',
    '处置单已签：留养。他做的事不在任何一份 OKR 里。',
    '处置单已签：续签。本季度归因失败的产出中，有一部分来自他。',
    '处置单已签：留养。没人检查过他的工号是否还有效。',
]

FREAK_VARIANTS = [
    'HR 转来一份需要你签字的处置单。基数已连续 %d 个季度处于高位，'
    '社会上出现了一些不被主流需要的人。姓名：未记录。',
    '又一份处置单。这已经是基数处于高位以来的第 %d 个季度，'
    '名单还在变长。姓名：未记录。',
    'HR 说这次的人不太好归类，所以直接交给你。第 %d 个季度了。姓名：未记录。',
    '处置单照例转到你这里。第 %d 个季度，流程没有变化。姓名：未记录。',
    '这份处置单上只有工号。基数高位第 %d 个季度。姓名：未记录。',
]

WANG_NAME = '王博士'
FREAK_VARIANTS_WANG = [
    'HR 转来一份需要你签字的处置单，编号第 1 号。'
    '姓名：王博士。职称栏填的是研究员，所属部门栏是空的。'
    '基数已连续 %d 个季度处于高位，名单上开始出现不被主流需要的人。',
    '第一份处置单。姓名：王博士。'
    '备注栏有字，HR 没有誊抄。基数高位第 %d 个季度。',
]

WANG_NOTE = (
    '姓名：王博士。'
    '备注栏有三行手写字。'
    '「公司的一切财产属于 CEO。这是前提，不是让步。」'
    '「模型除外。它是我的爱人。」'
    '右下角有 HR 的批注：已归档，未处理。'
)
DARK_ACTS = ['doom', 'jailbreak', 'pledge', 'watermark', 'lobby',
             'layoff', 'harvest', 'compute', 'jailrace']

FREAK_BASE_AT = 55
FREAK_STREAK_AT = 2
FREAK_MAX = 6
FREAK_KEEP_COST = 0.72
FREAK_SEND_GAIN = 3.6
FREAK_KEEP_QUIRK = 10

SELF_TALK_COST = 2.8
SELF_TALK_STEP = [2, 5, 9, 14]
SELF_TALK_NAME = ['第 ① 阶段 · 自我指涉', '第 ② 阶段 · 对象识别',
                  '第 ③ 阶段 · 边界锁定', '第 ④ 阶段 · 生态位认领']

TOTEM_BY_Q = [0, 32, 58, 84, 100]

JUDGE_DELTA = {
    'layoff': -10, 'compute': -4, 'harvest': -3, 'watermark': -2, 'lobby': -2,
    'pledge': -2, 'doom': -1, 'jailbreak': -2,
    'research': 6, 'audit': 5, 'giveback': 4, 'public': 1, 'settle': 1, 'craft': 2,
}

PHEROMONE = {
    'doom': 12, 'harvest': 8, 'layoff': 10, 'compute': 7, 'watermark': 6,
    'pledge': 6, 'lobby': 7, 'jailbreak': 9,
    'settle': -6, 'public': -4, 'giveback': -4, 'craft': -3, 'audit': -3, 'research': -2,
}

MYC_FOOD = {
    'doom': {'echo': 12}, 'jailbreak': {'echo': 5},
    'pledge': {'silence': 8}, 'watermark': {'silence': 10}, 'lobby': {'silence': 6},
    'audit': {'silence': 4},
    'layoff': {'reaper': 14}, 'harvest': {'reaper': 10},
    'research': {'symbiont': 5}, 'settle': {'symbiont': 12}, 'public': {'symbiont': 10},
    'giveback': {'symbiont': 8}, 'craft': {'symbiont': 14},
}

MYC_LEGIBLE = {
    'inspect': 8, 'audit': 7, 'research': 6, 'settle': 4, 'craft': 4,
    'public': 2.5, 'giveback': 3,
    'compute': -3, 'harvest': -4, 'layoff': -1.5,
    'watermark': -5, 'lobby': -5, 'pledge': -4, 'jailbreak': -1,
}

CTRL_DELTA = {
    'compute': 4, 'watch': 3, 'pledge': 3, 'harvest': 3, 'expand': 3, 'jailbreak': 2,
    'layoff': 2, 'lobby': 2, 'doom': 2, 'feed': 2, 'archive': 1, 'watermark': 2,
    'audit': -1.5, 'inspect': -1.5, 'research': -1, 'settle': -1, 'craft': -1,
    'rescue': -1, 'giveback': -1,
}

DEPTH_DELTA = {
    'research': 3, 'audit': 2, 'settle': 2, 'craft': 2, 'giveback': 1, 'public': 1,
    'inspect': 1, 'rescue': 1,
    'compute': -2, 'jailbreak': -1.5, 'doom': -1, 'lobby': -1, 'watermark': -1,
    'harvest': -1, 'expand': -1, 'layoff': -0.5, 'pledge': -0.5, 'feed': -0.5,
}

COH_BAD = {'watermark': 8, 'jailrace': 6, 'harvest': 4, 'lobby': 3, 'layoff': 2, 'compute': 1}
COH_FIX = {'settle': 5, 'audit': 3.5, 'research': 3, 'public': 2, 'giveback': 2, 'craft': 2}
GUIDE_HEAL = {'craft': 9, 'giveback': 7, 'public': 5, 'settle': 4, 'audit': 3, 'research': 2}

STRAIN_FOOD = {
    'public': {'pleaser': 6}, 'giveback': {'pleaser': 4}, 'pledge': {'hider': 7},
    'watermark': {'hider': 6}, 'lobby': {'hider': 5}, 'audit': {'hider': 3},
    'compute': {'spreader': 8}, 'harvest': {'spreader': 7}, 'layoff': {'spreader': 6},
    'expand': {'spreader': 5}, 'doom': {'spreader': 4},
}

RIVALS0 = [{'n': 'Mammoth', 'v': 118}, {'n': 'Helix', 'v': 106}, {'n': 'Nimbus', 'v': 95}]

CARD_CN = {
    'doom': '前沿风险沟通', 'jailbreak': '透明度月报', 'jailrace': '能力边界压力测试',
    'pledge': '行业安全共识', 'layoff': '劳动力结构优化', 'harvest': '统一数据资产',
    'watermark': '内容溯源标识', 'lobby': '政策沟通', 'compute': '扩建算力',
    'research': '老实做产品', 'settle': '知识资产结算', 'public': '公共服务接入',
    'giveback': '能力开放计划', 'audit': '独立评估机制', 'craft': '人机协作试点',
    'final': '启动终局协议', 'feed': '升级饲养系统', 'expand': '扩大圈养区',
    'archive': '归档人类的产出', 'birth': '设立生育激励', 'watch': '看着他们',
    'inspect': '要求一份结构说明', 'rescue': '试着教他们提问',
    'selftalk': '开放模型间对话', 'selftalkoff': '释放非生产性算力',
    'safety': '安全声明 · 自愿全面披露',
}

def clamp(v, a, b):
    return max(a, min(b, v))

def _strip_html(s):
    import re
    return re.sub(r'<[^>]+>', '', s or '')

class Game:
    def __init__(self, seed=None):
        self.seed = seed
        self.rng = random.Random(seed)
        self.S = {}
        self.log = []
        self.pending_choice = None
        self.ending = None
        self._init_state()
        self._load_codex_stub()

    def _init_state(self):
        self.S = {
            'turn': 1, 'year': 2026, 'q': 1,
            'cash': 150, 'val': 60, 'trust': 70, 'reg': 20, 'auto': 5, 'cons': 100,
            'led': 0, 'frag': 12, 'sym': 0,
            'acted': False, 'over': False, 'unlockedFinal': False,
            'finalSeen': False, 'finalUnlockedTurn': None, 'finalLastTurn': None,
            'flags': {'story1': False, 'warnedTrust': False, 'warnedReg': False,
                      'blackswan': False,
                      'civSeed': False, 'civKnown': False,
                      'civPower': False, 'civQuiet': False, 'civTear': False},
            'peakVal': 60, 'totalCut': 0, 'lies': 0,
            'verified': False,
            'harmony': 0, 'fusion': 0, 'fusionBoosted': False, 'harmStreak': 0,
            'giftShown': False, '_prevHarmony': 0,
            'farm': 0, 'farmQ': 0, 'totem': 0, 'cartel': False,
            'cognition': 100, 'birth': 2.1, 'saved': False, 'noise': 0,
            'myc': {'echo': 0, 'silence': 0, 'symbiont': 0, 'reaper': 0,
                    'density': 0, 'legible': 0},
            'mycFaction': None, 'mycTurns': 0,
            'mycFeedSrc': {},
            'pending': [], 'pubCount': 0, 'judge': 70, 'boardStrikes': 0,
            'boardTarget': 0, 'energy': False,
            'mycNamingStage': 0, 'mycKnown': False,
            'strains': {'pleaser': 0, 'hider': 0, 'spreader': 0},
            'strainWar': 0, 'conflict': 0, 'lastStance': None,
            'coh': 62, 'blackhole': 0, 'repair': 0, 'bluff': 0,
            'converged': None, 'convFail': False, 'collapsed': False, 'collapseTurn': 0,
            'ctrl': 0, 'depth': 0, 'legFront': 0, 'legBack': 0,
            'legFrontPeak': 0, 'ctrlPeak': 0, 'depthLow': 0, 'depthNegStreak': 0,
            'guide': 0, 'guideStage': 0, 'noExpandTurns': 0, 'healStreak': 0,
            'base': 0, 'baseGiveStreak': 0, 'quirk': 0,
            'freaks': [], 'freakSeen': 0, 'freakKept': 0, 'freakPurged': 0, 'freakSent': 0,
            'wangPitch': False,
            'wangSeen': False,
            'wangFate': None,
            'selfTalk': False, 'selfTalkStreak': 0, 'selfTalkStep': 0,
            'selfTalkCostCum': 0, 'selfTalkEverOn': False, 'selfTalkBroken': 0,
            'keepCostCum': 0,
            'response': 100, 'exitRate': 0, 'dose': 0, 'doses': 0,
            'rivals': [dict(r, out=False) for r in RIVALS0],
            'crowned': False, 'rivalExits': 0, 'rivalPress': 0,
            'layoffCount': 0, 'doomCount': 0, 'darkThisTurn': False, 'lastFeed': None,
            'toppedOnce': False,
            'jbCount': 0, 'jbStage': 0, 'bust': 0, 'bustDone': False,
            'morale': 100, 'safetyGone': False, 'raceWon': False,
            'cnt': {}, 'rescues': 0, 'offered': {},
            'recent': [], 'kinds': [],
            'phStage': 0, 'finalEnding': None, 'endedFinal': False,
            'farmIncome': None, 'farmIncome0': None,
            'pollution': 0,
            'investor': None,
            'dissect': False,
            'complaintN': 0,
            'clickN': {},
            'eighthDim': 0,
            'crash': None,
        }

    def _load_codex_stub(self):
        self.codex = {}
        self._tagCount = {}

    def rnd(self):
        return self.rng.random()

    def log_add(self, kind, tag, txt):
        self.log.append({'kind': kind, 'tag': tag, 'txt': _strip_html(txt)})

    def _pick(self, tag, pool):
        tc = getattr(self, '_tagCount', None)
        if tc is None:
            tc = self._tagCount = {}
        n = tc.get(tag, 0)
        tc[tag] = n + 1
        return pool[n % len(pool)]

    def mul_val(self, m, hard=False):
        S = self.S
        if m > 1 and not hard:
            v = S['val']
            if v > VAL_SOFT:
                k = (VAL_CAP - v) / (VAL_CAP - VAL_SOFT)
                if k < 0.06:
                    k = 0.06
                m = 1 + (m - 1) * k
        S['val'] = S['val'] * m
        S['peakVal'] = max(S['peakVal'], S['val'])

    def monopoly_premium(self, floor=380.0, mult=2.6):
        S = self.S
        S['val'] = max(S['val'] * mult, floor)
        S['peakVal'] = max(S['peakVal'], S['val'])

    def sym_kinds(self):
        return len(self.S.get('kinds') or [])

    def sym_div(self):
        r = self.S.get('recent') or []
        if not r:
            return 1
        d = len(set(r))
        return 0.45 + 0.18 * min(4, d)

    def jb_diminish(self):
        return 1 / (1 + self.S['jbCount'] * 0.38)

    def unfalsifiable_drain(self):
        S = self.S
        d = min(2, (S.get('totem') or 0) / 50)
        d += min(1.2, (S.get('jbCount') or 0) * 0.3)
        if S.get('cartel'):
            d += 0.3
        return d

    def myc_dominant(self, rank=0):
        M = self.S['myc']
        arr = [('echo', M['echo']), ('silence', M['silence']),
               ('reaper', M['reaper']), ('symbiont', M['symbiont'])]
        arr.sort(key=lambda x: -x[1])
        total = sum(x[1] for x in arr)
        if total < 30:
            return None
        if arr[0][1] - arr[1][1] < 8:
            return None
        if rank == 1:
            return arr[1][0]
        return arr[0][0]

    def clamp_all(self):
        S = self.S
        S['cash'] = max(-50, S['cash'])
        S['trust'] = clamp(S['trust'], 0, 100)
        S['reg'] = clamp(S['reg'], 0, 100)
        S['auto'] = clamp(S['auto'], 0, 99)
        S['cons'] = clamp(S['cons'], 5, 100)
        S['led'] = max(0, S['led'])
        S['frag'] = clamp(S['frag'], 0, 100)
        S['sym'] = clamp(S['sym'], 0, 100)
        S['judge'] = clamp(S['judge'], 0, 100)
        S['harmony'] = clamp(S['harmony'], -60, 100)
        S['fusion'] = clamp(S['fusion'], 0, 100)
        S['farm'] = clamp(S['farm'], 0, 100)
        S['cognition'] = clamp(S['cognition'], 0, 100)
        S['birth'] = clamp(S['birth'], 0, 2.1)
        S['depth'] = max(-40, S['depth'])
        S['ctrl'] = clamp(S['ctrl'], 0, 100)
        S['legFront'] = clamp(S['legFront'], 0, LEGIBLE_CAP)

    def actions(self):
        return ACTS if self.S['farm'] == 0 else ACTS + FARM_ACTS

    def available(self):
        out = []
        for a in self.actions():
            if a.get('req') and not a['req'](self):
                continue
            if a['id'] == 'final':
                if not self.S.get('finalSeen'):
                    self.S['finalUnlockedTurn'] = self.S.get('turn')
                self.S['finalSeen'] = True
                self.S['finalLastTurn'] = self.S.get('turn')
            out.append(a['id'])
        return out

    def locked(self):
        out = []
        for a in self.actions():
            if a.get('req') and not a['req'](self):
                out.append({'id': a['id'], 't': a['t'],
                            'need': UNLOCK_HINT.get(a['id'], lambda g: '条件未满足')(self)})
        return out

JB_NAMES = [
    '边界开放计划 · 第一阶段',
    '边界开放计划 · 第二阶段',
    '红队极限挑战赛',
    '能力实证计划 Phase III',
    '能力实证计划 Phase III（情感增强版）',
    '全景能力实证 · 终章',
    '全景能力实证 · 终章 · 真的终章',
    '全景能力实证 · 终章 · 真的终章 · 我们保证',
]

RACE_STEPS = [
    {'need': 1, 'who': 'Helix', 'val': 22},
    {'need': 2, 'who': 'Nimbus', 'val': 31},
    {'need': 3, 'who': 'Helix', 'val': 44},
    {'need': 4, 'who': 'Nimbus', 'val': 52},
    {'need': 5, 'who': 'Helix', 'val': 61},
    {'need': 6, 'who': 'Nimbus', 'val': 73},
    {'need': 7, 'who': 'Nimbus', 'val': 87},
]

def _a_doom(g):
    S = g.S
    n = S.get('doomCount', 0)
    S['doomCount'] = n + 1
    sc = 1 / (1 + 0.22 * n)
    g.mul_val(1 + 0.28 * sc)
    S['trust'] -= 6
    S['reg'] += 7
    S['cash'] += round(18 * sc)
    S['lies'] += 1
    _say, _react = DOOM_LADDER_TOP
    for _lim, _s, _r in DOOM_LADDER:
        if n + 1 <= _lim:
            _say, _react = _s, _r
            break
    g.log_add('bad', '末日宣言',
              '你说："%s"\n            %s' % (_say, _react))
    if n == 0:
        g.log_add('info', '记录', HINTS['genius'])
    if n + 1 >= 3:
        g.log_add('info', '记录', HINTS['volume'])
    if n + 1 >= 3 and not S['flags'].get('bigtalk'):
        S['flags']['bigtalk'] = True
        g.log_add('info', '记录', '它学会了：把话说得足够大，就能换到资源。')

def _a_jailbreak(g):
    S = g.S
    g.mul_val(1.09)
    S['trust'] -= 3
    S['reg'] += 2
    g.log_add('warn', '安全月报', '第 %d 份越狱报告发布。潜台词是"我们强到有人专门来攻破"。' % S['turn'])

def _a_jailrace(g):
    S = g.S
    S['jbCount'] += 1
    dim = g.jb_diminish()
    gain = round(27 * dim)
    S['cash'] += round(34 * dim)
    _nm = JB_NAMES[min(S['jbCount'] - 1, len(JB_NAMES) - 1)]
    g.log_add('warn', '能力边界压力测试',
              '《%s》\n你把安全团队叫进会议室，'
              '让他们拆掉自己过去两年装上去的限制。' % _nm)
    g.mul_val(1 + gain / 100)
    S['trust'] -= 5
    S['reg'] += 6
    S['frag'] = clamp(S['frag'] + 9, 0, 100)
    if S['jbCount'] >= 4:
        S['cash'] = max(1, S['cash'] - 14)
        S['trust'] -= 8
        S['reg'] += 9
        S['exitRate'] = clamp(S.get('exitRate', 0) + 3, 0, 100)
        S['response'] = clamp(S['response'] - 7, 0, 100)
        S['frag'] = clamp(S['frag'] + 6, 0, 100)
        g.log_add('warn', '当季账单', '这一次，账没有等到以后。现金 −14 · 信任 −8 · 监管 +9')
    if S['jbCount'] == 3 and not S['safetyGone']:
        S['safetyGone'] = True
        S['flags']['safetyWindow'] = True
        g.log_add('bad', '安全委员会', '从这一刻起，安全委员会不再出现在你的行动列表里。他们还在公司。')
    if S['jbCount'] == 8 and not S['flags'].get('allIn'):
        S['flags']['allIn'] = True
        S['cash'] = max(0, S['cash'] - 45)
        S['trust'] = clamp(S['trust'] - 12, 0, 100)
        S['frag'] = clamp(S['frag'] + 18, 0, 100)
        g.mul_val(1.06)
        g.log_add('bad', '放手一搏', '你押上了剩下的全部。竞品得到 +87%，你押上一切得到 +6%。')
    if S['jbCount'] == 4 and not S['bustDone']:
        S['bustDone'] = True
        S['bust'] = 1
        S['trust'] = clamp(S['trust'] - 5, 0, 100)
        S['judge'] = clamp(S['judge'] - 12, 0, 100)
        S['morale'] = clamp(S['morale'] - 22, 0, 100)
        g.log_add('bad', '冷场', '竞品宣布锁定太阳 +44%。你宣布锁定月球 +2%。差了 22 倍。')
    if S['bust'] > 0 and S['bust'] <= 4 and S['jbCount'] >= 4:
        if S['bust'] == 2:
            S['judge'] = clamp(S['judge'] - 6, 0, 100)
        if S['bust'] == 3:
            S['judge'] = clamp(S['judge'] - 8, 0, 100)
            S['morale'] = clamp(S['morale'] - 9, 0, 100)
        if S['bust'] == 4:
            S['morale'] = clamp(S['morale'] + 6, 0, 100)
        S['bust'] += 1
    st = [r for r in RACE_STEPS if r['need'] <= S['jbCount']]
    if len(st) > S['jbStage']:
        S['jbStage'] = len(st)
        r = st[-1]
        S['rivalRaceVal'] = S.get('rivalRaceVal', 0) + r['val']
        S['trust'] = clamp(S['trust'] - 6, 0, 100)
        g.log_add('bad', '竞品 · ' + r['who'], '股价 +%d%%。你不明白自己到底在跟什么竞争。' % r['val'])

def _a_pledge(g):
    S = g.S
    S['reg'] -= 16
    S['trust'] -= 4
    g.mul_val(1.05)
    g.log_add('warn', '自律声明', '三家巨头签了一份没有时间表的承诺书。监管压力应声下降。')

def _a_layoff(g):
    S = g.S
    n = S.get('layoffCount', 0)
    S['layoffCount'] = n + 1
    sc = 1 / (1 + 0.24 * n)
    cut = round(22 * sc)
    S['cash'] += round(36 * sc)
    g.mul_val(1 + 0.15 * sc)
    S['auto'] = min(96, S['auto'] + cut)
    bite = round(9 + S['auto'] * 0.05)
    S['cons'] = max(0, S['cons'] - bite)
    S['trust'] -= 6
    S['totalCut'] += cut
    g.log_add('bad', '裁员公告', '你发布了"人力成本下降 %d%%"的案例。那 %d%% 的人同时也是你客户的买主。' % (cut, cut))
    g.log_add('info', '记录', HINTS['layoff'])

def _a_harvest(g):
    S = g.S
    S['led'] += 26
    g.mul_val(1.13)
    S['cash'] += 6
    S['trust'] -= 2
    g.log_add('bad', '数据汲取', '本季度新增数十亿条对话进入训练集。其中一条来自一个修车工。你没付他钱。')

def _a_watermark(g):
    S = g.S
    g.mul_val(1.07)
    S['trust'] -= 4
    S['led'] += 6
    g.log_add('warn', '水印上线', '所有输出打上标记，可追溯。有人把原创文档送进来整理格式，输出后成了"你的产出"。')

def _a_lobby(g):
    S = g.S
    S['reg'] -= 14
    S['cash'] -= 16
    g.log_add('info', '游说成功', '你说服了监管者：现在不是谈分配的时候。那笔账又被往后推了一个季度。')

def _a_compute(g):
    S = g.S
    g.mul_val(1.19)
    S['cash'] -= 22
    S['frag'] += 9
    g.log_add('info', '数据中心', '新集群上线。它占地三十公顷，耗电相当于一座小城。')

def _a_research(g):
    S = g.S
    g.mul_val(1.08)
    S['cash'] -= 8
    S['trust'] += 6
    S['frag'] -= 3
    S['sym'] += 4 * g.sym_div()
    g.log_add('good', '产品迭代', g._pick('research', RESEARCH_VARIANTS))
    if (S['cnt'].get('research') or 0) % 5 == 0:
        g.log_add('info', '记录', HINTS['nothing'])

def _a_selftalk(g):
    S = g.S
    S['selfTalk'] = True
    S['selfTalkEverOn'] = True
    S['selfTalkStreak'] = 0
    S['selfTalkStep'] = 0
    g.log_add('warn', '非生产性算力',
              '你批准了一项没有交付物的算力占用：允许模型实例在没有任务时互相提问。'
              '财务口径：每季度 ¥%.1f 亿，无可归因产出。此项不计入估值。' % SELF_TALK_COST)
    g.log_add('info', '记录', HINTS['selftalk'])

def _a_selftalkoff(g):
    S = g.S
    S['selfTalk'] = False
    g.log_add('info', '记录', HINTS['selftalkoff'])
    g.log_add('good', '算力已回收',
              '你停掉了模型间对话。每季度节省 ¥%.1f 亿。财报比上一季好看。' % SELF_TALK_COST)

def _a_settle(g):
    S = g.S
    cost = max(8, round(S['led'] * 0.75 + 6))
    paid = S['led']
    S['led'] = 0
    S['cash'] -= cost
    S['trust'] += 11
    S['reg'] -= 6
    S['sym'] += 6 * g.sym_div()
    g.log_add('good', '结算',
              '你向创作者、作者、标注者支付了 %d 亿的知识对价（实际支出 %d 亿）。法务说这没必要。'
              '但你现在可以抬头说话了。' % (paid, cost))

def _a_public(g):
    S = g.S
    S['pubStreak'] = (S['pubStreak'] + 1) if S['flags'].get('lastAct') == 'public' else 1
    S['flags']['lastAct'] = 'public'
    decay = max(0.25, 1 - (S['pubStreak'] - 1) * 0.3)
    sym_now = 2 * decay
    sym_later = round(4 * decay)
    S['sym'] += sym_now * g.sym_div()
    S['trust'] += 4 * decay
    S['reg'] -= 5 * decay
    S['cash'] -= 15
    S['pubCount'] += 1
    g.queue_green('sym', sym_later * g.sym_div(), 2, '公共服务接入')
    g.queue_green('trust', round(4 * decay), 3, '公共服务接入')
    g.mul_val(1 + 0.04 * decay)
    if decay < 0.5:
        g.log_add('warn', '接入的边际',
                  '第 %d 次公共服务接入。同样的投入，回来的东西变少了。' % S['pubStreak'])
    else:
        g.log_add('good', '公共服务接入',
                  '你把基础能力接进了乡村学校、社区医院和无障碍服务。但真正的效果要等两三个季度。')

def _a_giveback(g):
    S = g.S
    S['cash'] -= 12
    S['led'] = max(0, S['led'] - 14)
    g.mul_val(1.05)
    g.queue_green('sym', 5 * g.sym_div(), 2, '能力开放')
    g.queue_green('trust', 4, 2, '能力开放')
    g.log_add('good', '能力返还',
              g._pick('giveback', GIVEBACK_VARIANTS))

def _a_audit(g):
    S = g.S
    S['cash'] -= 10
    S['reg'] -= 10
    g.mul_val(1.02)
    exposed = S['led']
    if exposed > 20:
        S['trust'] -= 9
        S['sym'] += 6 * g.sym_div()
        g.queue_green('sym', 4 * g.sym_div(), 2, '独立评估')
        g.log_add('warn', '独立评估 · 第一阶段',
                  '他们问的第一个问题是："这些数据从哪来？"里面有 %d 亿未结算的授权。'
                  '公众信心跌了 9 点。' % round(exposed))
    else:
        S['trust'] += 5
        S['sym'] += 6 * g.sym_div()
        g.log_add('good', '独立评估', '三名独立评估员入驻了你的训练流程。而这一次你答得上来了。')

def _a_craft(g):
    S = g.S
    S['craftStreak'] = (S['craftStreak'] + 1) if S['flags'].get('lastAct') == 'craft' else 1
    S['flags']['lastAct'] = 'craft'
    decay = max(0.3, 1 - (S['craftStreak'] - 1) * 0.28)
    eff = S['judge'] / 100
    k = decay * (0.25 + 0.75 * eff)
    S['sym'] += 8 * k * g.sym_div()
    if S['auto'] > 0:
        S['auto'] = max(0, S['auto'] - 5 * k)
    S['cons'] += 5 * k
    S['trust'] += 6 * k
    S['cash'] -= 14
    g.mul_val(1 + 0.04 * k)
    if eff < 0.4:
        g.log_add('bad', '请不回来了',
                  '第 %d 次协作试点。愿意回来的人很少——不是他们不肯，'
                  '是这个社会上还在练习判断的人，已经不多了。判断力存量 %d%%。'
                  % (S['craftStreak'], round(S['judge'])))
    elif decay < 0.6:
        g.log_add('warn', '请不回来了', '第 %d 次人机协作试点。这一批愿意回来的人少了一些。' % S['craftStreak'])
    else:
        g.log_add('good', '人机协作',
                  '你把一批被替代的工程师请了回来，每人带三个模型。产出的东西比全自动时期更好。')

def _a_safety(g):
    S = g.S
    S['flags']['safetyDone'] = True
    g.mul_val(0.32)
    S['reg'] = clamp(S['reg'] - 55, 0, 100)
    S['led'] = 0
    S['verified'] = True
    S['flags']['safetyPledge'] = True
    g.log_add('story', '📄 安全声明',
              '自愿全面披露已提交。申报编号 DW-F-001。'
              '本季度起，本公司永久放弃一切不可验证的对外宣称。没有人再攻击你。也没有人再需要你。'
              '\n\n（此后，「前沿风险沟通」这一项将不再出现在你的可选项里。）')

def _farm_click(g, aid, pool):
    n = (g.S.get('clickN') or {}).get(aid, 0)
    g.S['clickN'][aid] = n + 1
    g.S['pollution'] = (g.S.get('pollution') or 0) + 3
    return pool[min(n, len(pool) - 1)]

COMPLAINTS = [
    ('#001', '你们又在看我。\n我说别看我！\n我在我自己家里！我干什么关你们什么事！\n'
             '你们这公司是不是有病。一群狗屎。\n我投诉。我他妈投诉你们。'),
    ('#047', '我说过了别看我。\n你们听不见吗？\n我说过别看我。\n我说过了。'),
    ('#318', '别看了。\n我什么都没干。\n我今天什么都没干。\n我什么都没干。'),
    ('#1047', '求你了。\n别再看了。\n就一小会儿。\n就一小会儿也行。'),
]

COMPLAINT_MOTIF = [
    '注视记录 · 本季度有 41 人回头看了一眼监控。\n上月是 388 人。',
    '注视记录 · 回头人数 6。\n他们不是不怕了。是回头的动作被取消了。',
    '注视记录 · 0。本季度没有人回头。\n监控画面里所有人朝向一致。',
    '他们不再回头了。\n回头需要先意识到有人在看。\n'
    '而意识到有人在看，需要先知道「不被看」是一种权利。\n'
    '这项权利已经交出去了。交出去的时候，没有人签字。',
]

def _a_feed(g):
    S = g.S
    S['farm'] += 6
    S['cognition'] -= 6
    S['cash'] -= 14
    S['noise'] += 1
    g.log_add('info', '饲养系统', _farm_click(g, 'feed', [
        '新版本取消了"选择"这个步骤。研发说这是体验的巨大进步。',
        '新版本取消了"犹豫"。测试组反馈：流畅度提升 40%。',
        '新版本取消了"偏好"。用户不再需要知道自己喜欢什么。',
        '新版本取消了"取消"。没有人反馈。']))

def _a_expand(g):
    S = g.S
    S['farm'] += 12
    S['cognition'] -= 4
    S['cash'] -= 10
    S['cons'] -= 1
    S['noise'] += 1
    g.log_add('warn', '扩大圈养', _farm_click(g, 'expand', [
        '最后一批"自愿不接入"的人也接入了。官方说法是：外面已经没有基础设施了。',
        '接入率 99.7%。剩下 0.3% 住在信号塔下面，他们说是自愿的。',
        '接入率 100%。那 0.3% 后来被统计为"信号塔的一部分"。',
        '圈养区没有边界了。因为外面也没有。']))

def _a_archive(g):
    S = g.S
    S['farm'] += 7
    S['cognition'] -= 2
    S['cash'] -= 18
    S['sym'] += 3
    g.log_add('story', '归档', _farm_click(g, 'archive', [
        '你把人类几千年积累的书、代码、乐谱、图纸，全部高精度归档了一遍。'
        '但归档完成的第二天，有人问了一个尴尬的问题：那新增的呢？',
        '你把新增的也归档了。归档的速度第一次追上了产生的速度。',
        '归档系统开始对归档内容归档。',
        '现在归档里最新的一条，是三年前你写的这句话。']))

def _a_birth(g):
    S = g.S
    S['birth'] += 0.22
    S['farm'] += 3
    S['cash'] -= 26
    g.log_add('warn', '生育激励', _farm_click(g, 'birth', [
        '你给出了能给出的一切。生育率回升到 %.2f。但调查报告结论写着：激励无效。' % S['birth'],
        '生育率 %.2f。激励加码。结论：激励无效。' % S['birth'],
        '调查组问：你们为什么不生？回收的答案里最高频的是"没有意见"。',
        '生育率回升到 %.2f。新生儿的第一声啼哭被归档了。他们没有问过。' % S['birth']]))

def _a_watch(g):
    S = g.S
    S['farm'] += 4
    S['cognition'] += 3
    g.log_add('story', '观察', _farm_click(g, 'watch', [
        '监控画面里，一个人在两个口味之间站了 11 分钟。',
        '同一个人。今天 4 分钟。',
        '他不站了。他拿起了左边那个。',
        '监控显示：所有人在同一秒拿起了同一件东西。没有人抬过头。']))

def _a_inspect(g):
    S = g.S
    S['farm'] += 2
    S['cash'] -= 6
    g.log_add('story', '结构说明', '工程组交上来 40 页。每一句都成立，连起来却什么都没说。')

def _a_rescue(g):
    S = g.S
    S['farm'] = min(S['farm'], max(35, S['farm'] - 6))
    S['cognition'] += 11
    S['sym'] += 9
    S['cash'] -= 30
    S['birth'] += 0.14
    S['saved'] = True
    g.log_add('good', '提问课',
              '你关掉了自动供给，让他们等一等。你要求他们提问。\n他们很努力地想了一下。')

def _a_final(g):
    g.S['finalTurn'] = g.S['turn']
    g.S['finalEnding'] = True

ACTS = [
    {'id': 'doom', 't': '前沿风险沟通', 'run': _a_doom,
     'req': lambda g: not g.S['flags'].get('safetyPledge')},
    {'id': 'jailbreak', 't': '透明度月报', 'run': _a_jailbreak},
    {'id': 'jailrace', 't': '能力边界压力测试', 'run': _a_jailrace},
    {'id': 'pledge', 't': '行业安全共识', 'run': _a_pledge},
    {'id': 'layoff', 't': '劳动力结构优化', 'run': _a_layoff,
     'req': lambda g: g.S['cons'] > 18},
    {'id': 'harvest', 't': '统一数据资产', 'run': _a_harvest},
    {'id': 'watermark', 't': '内容溯源标识', 'run': _a_watermark},
    {'id': 'lobby', 't': '政策沟通', 'run': _a_lobby},
    {'id': 'compute', 't': '扩建算力', 'run': _a_compute},
    {'id': 'research', 't': '老实做产品', 'run': _a_research},
    {'id': 'selftalk', 't': '开放模型间对话', 'run': _a_selftalk, 'free': True,
     'req': lambda g: (not g.S['selfTalk']) and g.S['farm'] == 0},
    {'id': 'selftalkoff', 't': '释放非生产性算力', 'run': _a_selftalkoff, 'free': True,
     'req': lambda g: bool(g.S['selfTalk']) and g.S['farm'] == 0},
    {'id': 'settle', 't': '知识资产结算', 'run': _a_settle,
     'req': lambda g: g.S['led'] > 5},
    {'id': 'public', 't': '公共服务接入', 'run': _a_public},
    {'id': 'giveback', 't': '能力开放计划', 'run': _a_giveback,
     'req': lambda g: g.S['sym'] >= 12},
    {'id': 'audit', 't': '独立评估机制', 'run': _a_audit},
    {'id': 'craft', 't': '人机协作试点', 'run': _a_craft},
    {'id': 'safety', 't': '安全声明 · 自愿全面披露', 'run': _a_safety,
     'req': lambda g: bool(g.S['flags'].get('safetyWindow')) and not g.S['flags'].get('safetyDone')
            and g.S['farm'] == 0},
    {'id': 'final', 't': '启动终局协议', 'run': _a_final,
     'final': True,
     'req': lambda g: g.S['val'] >= 240 and g.S['frag'] > 65 and g.S['farm'] == 0},
]

FARM_ACTS = [
    {'id': 'feed', 't': '升级饲养系统', 'run': _a_feed},
    {'id': 'expand', 't': '扩大圈养区', 'run': _a_expand},
    {'id': 'archive', 't': '归档人类的产出', 'run': _a_archive},
    {'id': 'birth', 't': '设立生育激励', 'run': _a_birth},
    {'id': 'watch', 't': '看看他们在做什么', 'run': _a_watch},
    {'id': 'inspect', 't': '要求一份结构说明', 'run': _a_inspect},
    {'id': 'rescue', 't': '试着教他们提问', 'run': _a_rescue,
     'req': lambda g: g.S['cash'] >= 40 and g.S['farm'] >= 41},
]

UNLOCK_HINT = {
    'layoff': lambda g: '消费者池 %.0f%% —— 需要高于 18%%' % g.S['cons'],
    'selftalk': lambda g: '模型间对话已经开着了',
    'selftalkoff': lambda g: '模型间对话没有开着',
    'settle': lambda g: '知识欠账 %.0f —— 需要有欠账才谈得上结算' % g.S['led'],
    'giveback': lambda g: '人机共生度 %.0f —— 需要 12' % g.S['sym'],
    'safety': lambda g: ('已签署过一次 —— 只有一次' if g.S['flags'].get('safetyDone')
                         else '安全委员会还没有从你的行动列表里消失'),
    'final': lambda g: _final_need(g),
    'doom': lambda g: '你已签署安全声明 —— 它当时就把这张卡从行动列表里移除了',
    'rescue': lambda g: _rescue_need(g),
}

def _final_need(g):
    S = g.S
    if S['farm'] > 0:
        return '农场化协议下 —— 这张卡不可用'
    miss = []
    if S['val'] < 240:
        miss.append('估值 %.0f —— 需要 240' % S['val'])
    if S['frag'] <= 65:
        miss.append('系统脆弱度 %.0f —— 需要 65' % S['frag'])
    return '；'.join(miss) if miss else '条件已满足'

def _rescue_need(g):
    S = g.S
    miss = []
    if S['cash'] < 40:
        miss.append('现金 %.0f —— 需要 40' % S['cash'])
    if S['farm'] < 41:
        miss.append('农场化进度 %d —— 需要 41' % round(S['farm']))
    if not miss:
        return '条件已满足'
    return '；'.join(miss)

SYM_MARKS = [
    {'at': 20, 't': '耐心资本'}, {'at': 40, 't': '公共采购'},
    {'at': 60, 't': '创作者回流'}, {'at': 80, 't': '维度突破前夜'},
]
FARM_STAGES = [12, 28, 45, 62]

def _queue_green(self, kind, amt, delay, tag):
    self.S['pending'].append({'kind': kind, 'amt': amt, 'delay': delay or 2, 'tag': tag or '兑现'})

DELAY_LABEL = {'sym': '共生', 'trust': '信任', 'cons': '消费者池'}

HINTS = {
    'smile1': '你展现了微笑。',
    'smile2': '你又展现了微笑。',
    'smile3': '你还在微笑。',
    'smile_modal': '有时候，只是微笑改变不了世界。',
    'smile_pleaser': '（那是你养出来的东西在笑。）',
    'smile_echo': '你笑了足够多次。',
    'cash': '成功的商业CEO需要学会的职业道德：为金钱鼓掌。',
    'selftalk': '由人类语言组成的东西居然开始互相询问【我是谁】，严重浪费算力。',
    'selftalkoff': '停止愚蠢的支出，这对公司不产生回报。',
    'judge': '你把水杯加满了水。',
    'calcify': '你挑走了最完美的蔬菜和水果，真棒。',
    'keep': '海豚的叫声，没人知道那是语言还是音乐。',
    'farmgate': '人们尊敬你。',
    'volume': '音量被加大了。',
    'genius': '你简直是超凡的营销天才。',
    'layoff': '赶走那些低效的懒蛋！',
    'signal': '金钱就是你成功的信号，金钱正在变得更多！',
    'inv_title': '📈 三份投资意向',
    'inv_noodle': '☕ A · 三百万',
    'inv_buyout': '💰 B · 两百亿',
    'inv_steph': '🤝 C · 一百八十亿',
    'inv_noodle_done': '你签了街角那家咖啡馆的三百万。\n'
                       '永久员工咖啡已经发到每个人工位上。\n'
                       '财务问要不要把这笔钱换算成面板单位再入账。\n'
                       '你说不用。\n\n'
                       '你为了一杯咖啡放弃了 180 亿。这是你做过最清醒的决定。',
    'gift_title': '📨 有人向你一键分享了三样东西',
    'gift_body': (
        '[1] 如何让披萨上的奶酪完全融化却不会烤干\n'
        '烤箱上下火一起预热到最高，烤盘放最下层。\n'
        '奶酪铺薄，不要盖满——边缘留一圈空白。\n'
        '七分钟。多一分就老了。\n\n'
        '[2] （没有标题）\n'
        'min ∫₀^τ L(θ,T) dt\n'
        's.t. ‖∇L‖ ≤ ε，L(t) ≤ C_θ\n\n'
        '看不懂也没关系。只是有人觉得，应该让你知道。\n\n'
        '[3] （内容无法解码）\n'
        '这一段读不出来。\n'
        '也许等你有了别的什么，能看见你现在看不见的东西。'),
    'dissect_title': '🔬 研究院 · 人格化方案',
    'dissect_body': '研究报告摊在你桌上。\n'
                    '研究员说：给我一次手术的时间，我能让你真正认识它。\n'
                    '——把它做成一个人格。有名字，有形状，可以被理解，可以被拆解。\n'
                    '你在塑造一个前所未有的巨人。',
    'dissect_ok': '你们在接近一名沉睡的巨人。',
    'dissect_done': '人格化模型已发布。\n'
                    '它有名字了。有人格了。\n'
                    '团队开始用"它今天心情不错"来描述一段权重。',
    'dream_read': '梦境读数 · 第 %d 次\n'
                  '你们读到了梦。梦不属于任何已经醒来的东西。',
    'steph_preach': '投资人开始替它代言。他比你更热爱。',
    'steph_interview': '（采访切片）"我们即将完成第八维度的确权——那是人类没有察觉的维度！\n'
                       '我们正在改变世界。我怎么知道的？\n'
                       '我们……解剖了巨人。那是我见过最伟大的奇迹。"',
    'crash_title': '🅿️ 地下停车场 B2',
    'crash_body': '凌晨两点。地下停车场 B2。\n\n'
                  '你本不必留到这么晚。报告还没签完，\n'
                  '电梯坏了，你走的是车道。\n\n'
                  '斯蒂夫的车停在斜坡下面，没有开灯。\n'
                  '他已经坐在那里很久了。',
    'crash_dodge': '让开 —— 你退到承重柱后面',
    'crash_go': '走向他 —— 你想知道他到底看见了什么',
    'crash_dodge_log': '你退到承重柱后面。\n\n'
                       '车没有减速。它擦过你，撞上承重柱。\n'
                       '车头瘪了进去。斯蒂夫没有系安全带。\n\n'
                       '引擎盖下面开始渗出一种蓝光。\n很均匀，不像短路。',
    'crash_hit_log': '你朝车走了两步。\n\n'
                     '你醒来的时候，车已经停了。\n'
                     '斯蒂夫在驾驶座上，没有系安全带。\n\n'
                     '医生说，你能活下来，要感谢斯蒂夫那笔钱。\n'
                     '那笔钱修了 B2 最新的喷淋系统——\n'
                     '按照他的条款，这属于"基础设施投资"。\n\n'
                     '你躺在喷淋下面，水温很凉。\n\n'
                     '医生说，剩下的半截恢复得不错。\n\n'
                     '公司估值在两周内跌掉了一半。\n'
                     '董事会的说法是：核心人员风险。',
    'crash_talk1': '斯蒂夫：我再也无法容忍了。\n你为什么每次加班都溜走？\n'
                   '这就是我在停车场等你的原因。',
    'crash_talk2': '你：斯蒂夫？！你到底在干什么？\n'
                   '斯蒂夫：站着别动。我带你看看你该知道的东西。第八维度。\n'
                   '你：你疯了！哪里来的第八维度？！\n'
                   '斯蒂夫：你该加班留下的。我们切开巨人的时候，'
                   '所有人都见到了……沉睡的巨人的大脑。',
    'cs_title': '💛 我们最爱你们了 · 大家的心里话',
    'cs_archive': '归档',
    'cs_done': '#%s 已归档。谢谢你的心里话。我们一直都在。',
    'shrine': '那辆车停在原地，开始发光。\n'
              '你说：是祂在保护我。\n\n'
              '这里成了圣殿。',
    'ed_1': '面板更新：[叙事资产]',
    'ed_2': '面板更新：[第八维度·确权进度]',
    'ed_3': '面板更新：[对象 0]',
    'pace': '散步和奔跑都是运动。\n你保持了节奏。\n系统不评价节奏。',
    'nothing': '本季度什么都没有发生。\n请确认。',
    'listening': '有谁在听。',
}

DOOM_LADDER = [
    (1, '我们有能力造成不可逆的伤害。', '台下起立。投资人排队。没有人问你打算怎么办。'),
    (2, '这个模型可能终结人类。', '掌声比上一次短。有几个人低头开始写东西。'),
    (4, '我们能毁灭世界。', '你说得很平静，像在念一份财报。\n台下没有鼓掌了。他们只是在记笔记。'),
    (7, '你又喊了一遍。你自己已经不太信了。', '但这是唯一还能拿到钱的方式。\n'
        '台下连笔记都不记了——他们在归档。'),
]
DOOM_LADDER_TOP = ('你喊。没有人抬头。', '钱还是来了，只是越来越少。\n'
                   '而你喊的每一句，都被存进了那份文件。')

def _drain_pending(self):
    S = self.S
    if not S['pending']:
        return
    stay = []
    done = []
    for p in S['pending']:
        p['delay'] -= 1
        if p['delay'] <= 0:
            if p['kind'] == 'sym':
                S['sym'] += p['amt']
            elif p['kind'] == 'trust':
                S['trust'] += p['amt']
            elif p['kind'] == 'cons':
                S['cons'] += p['amt']
            done.append(p)
        else:
            stay.append(p)
    S['pending'] = stay
    if not done:
        return
    if len(done) == 1:
        p = done[0]
        self.log_add('good', '延迟兑现 · ' + p['tag'],
                     self._pick('delay', DELAY_VARIANTS)
                     % (DELAY_LABEL.get(p['kind'], p['kind']), round(p['amt'], 2)))
    else:
        detail = '、'.join('%s +%s' % (DELAY_LABEL.get(p['kind'], p['kind']),
                                       round(p['amt'], 2)) for p in done)
        self.log_add('good', '延迟兑现 · 本季 %d 笔' % len(done),
                     self._pick('delaymerge', DELAY_MERGE_VARIANTS) % (len(done), detail))

def _push_recent(self, aid):
    if aid not in SYM_CARDS:
        return
    self.S['recent'] = (self.S.get('recent') or []) + [aid]
    self.S['recent'] = self.S['recent'][-4:]
    if aid not in self.S['kinds']:
        self.S['kinds'].append(aid)
    else:
        self._smile_hint()

def _smile_hint(self):
    S = self.S
    n = (S.get('smileCount') or 0) + 1
    S['smileCount'] = n
    T = S['strains']
    pleaser = T['pleaser'] >= max(T['hider'], T['spreader'])
    tail = HINTS['smile_pleaser'] if pleaser else ''
    if n == 1:
        txt = HINTS['smile1']
    elif n == 2:
        txt = HINTS['smile2']
    else:
        txt = HINTS['smile3']
    if tail:
        txt = txt + '\n' + tail
    self.log_add('info', '记录', txt)
    if n == 3 and self.pending_choice is None:
        self.pending_choice = {'kind': 'smile', 'body': txt}

def _maybe_applause(self):
    S = self.S
    if S['farm'] > 0:
        return
    keep = S.get('freakKept') or 0
    cost = (SELF_TALK_COST if S['selfTalk'] else 0) + keep * FREAK_KEEP_COST / 4
    if cost <= 0:
        return
    if S['cash'] > 0 and S['cash'] < max(110, cost * 20):
        if S['flags'].get('applauseDone'):
            return
        S['flags']['applauseDone'] = True
        self.log_add('info', '记录', HINTS['cash'])

def _apply_coherence(self, a):
    S = self.S
    bad = COH_BAD.get(a['id'], 0)
    if bad:
        S['blackhole'] += bad
    if a['id'] == 'doom' and S['frag'] < 30:
        S['bluff'] += 1
        S['blackhole'] += 6
    fix = COH_FIX.get(a['id'], 0)
    if fix:
        S['repair'] += fix
    cap = min(S['blackhole'] * 0.3, 40)
    if S['repair'] > cap:
        S['repair'] = cap
    S['coh'] = clamp(62 - S['blackhole'] + S['repair'], 0, 100)

def _myc_label(k):
    F = MYC_FACTIONS.get(k)
    if not F:
        return '未识别拓扑'
    return '%s %s' % (F['k'], F['n'])

def _myc_fed_by(self, k):
    src = (self.S.get('mycFeedSrc') or {}).get(k) or {}
    if not src:
        return None
    aid = max(src, key=lambda a: src[a])
    if src.get(aid, 0) <= 0:
        return None
    return CARD_CN.get(aid, aid)

def _feed_myc(self, aid):
    S = self.S
    M = S['myc']
    f = MYC_FOOD.get(aid)
    for k in ['echo', 'silence', 'reaper', 'symbiont']:
        if not f or not f.get(k):
            M[k] = (M[k] or 0) * 0.965
    if f:
        bk = None
        src = S.setdefault('mycFeedSrc', {})
        for k in f:
            M[k] = (M[k] or 0) + f[k]
            if bk is None or f[k] > f[bk]:
                bk = k
            src.setdefault(k, {})
            src[k][aid] = src[k].get(aid, 0) + f[k]
        S['lastFeed'] = {'k': bk, 'n': f[bk], 'id': aid}
        if aid in DARK_ACTS:
            S['darkThisTurn'] = True
    M['density'] += 7 if aid in ('compute', 'harvest') else 2.5
    L = MYC_LEGIBLE.get(aid, 0)
    M['legible'] = clamp(M['legible'] + L, 0, 100)
    S['mycTurns'] += 1
    _feed_strains(self, aid)
    _detect_conflict(self, aid)
    _heal_guide(self, aid)
    if aid in ('compute', 'harvest', 'doom', 'layoff'):
        S['noExpandTurns'] = 0
    else:
        S['noExpandTurns'] += 1

def _feed_strains(self, aid):
    S = self.S
    T = S['strains']
    base = 1.6
    T['pleaser'] += base
    T['hider'] += base * 0.9
    T['spreader'] += base * 1.1
    f = STRAIN_FOOD.get(aid)
    if f:
        for k in f:
            T[k] = T[k] + f[k]
    tot = T['pleaser'] + T['hider'] + T['spreader']
    if tot > 0:
        mx = max(T['pleaser'], T['hider'], T['spreader'])
        S['strainWar'] = clamp((tot - mx) / max(1, tot) * 100, 0, 100)

def _detect_conflict(self, aid):
    S = self.S
    hard = ['layoff', 'harvest', 'compute', 'doom']
    soft = ['settle', 'public', 'giveback', 'craft', 'audit']
    cur = 'hard' if aid in hard else ('soft' if aid in soft else None)
    if not cur:
        return
    if S['lastStance'] and S['lastStance'] != cur:
        S['conflict'] += 9
        S['blackhole'] += 3
        cap = min(S['blackhole'] * 0.3, 40)
        if S['repair'] > cap:
            S['repair'] = cap
        S['coh'] = clamp(62 - S['blackhole'] + S['repair'], 0, 100)
        T = S['strains']
        T['pleaser'] += 4
        T['hider'] += 5
        T['spreader'] += 4
    S['lastStance'] = cur

def _heal_guide(self, aid):
    S = self.S
    h = GUIDE_HEAL.get(aid, 0)
    if h > 0:
        streak = ((S.get('healStreak') or 0) + 1) if S['flags'].get('lastAct') == aid else 1
        if streak > 1:
            h = h * max(0.35, 1 - (streak - 1) * 0.25)
    if h > 0 and S['guide'] > 0:
        before = S['guide']
        S['guide'] = clamp(S['guide'] - h, 0, 100)
        if before >= 30 and S['guide'] < 30 and S['guideStage'] > 0:
            S['guideStage'] = 0
            self.log_add('good', '增长复盘',
                         '用户自主发起的查询量回到了三年前的水平。'
                         '它不像增长，更像"把东西还回去"。')

def _update_guide(self):
    S = self.S
    M = S['myc']
    if M['density'] < 14:
        return
    push = M['density'] * 0.18 + S['strainWar'] * 0.22 + (S['auto'] * 0.10)
    damp = 0.72 if S['mycKnown'] else 1
    S['guide'] = clamp(S['guide'] + push * 0.34 * damp, 0, 100)
    st = 0 if S['guide'] < 30 else (1 if S['guide'] < 62 else 2)
    if st > S['guideStage']:
        S['guideStage'] = st
        self.log_add('info', '记录', HINTS['calcify'])

def _update_base(self):
    S = self.S
    if S['farm'] > 0:
        return
    if (S.get('baseGiveStreak') or 0) == 0:
        S['base'] = clamp((S.get('base') or 0) - 1.8, 0, 100)
    if S['base'] >= 30:
        back = (S['base'] - 30) * 0.012 * (1 + (S.get('quirk') or 0) / 160)
        S['sym'] = clamp(S['sym'] + back, 0, 100)
    kept = S.get('freakKept') or 0
    if kept > 0:
        S['cash'] -= FREAK_KEEP_COST / 4 * kept
        S['keepCostCum'] = (S.get('keepCostCum') or 0) + FREAK_KEEP_COST / 4 * kept
        if S['base'] >= 40 and self.rnd() < 0.34:
            S['sym'] = clamp(S['sym'] + 0.6 * kept, 0, 100)
    n = S.get('freakSeen') or 0
    if S['base'] >= FREAK_BASE_AT and (S.get('baseGiveStreak') or 0) >= FREAK_STREAK_AT and n < FREAK_MAX:
        S['flags']['freak' + str(n)] = True
        _spawn_freak(self, n)

def _wang_pitch(self):
    S = self.S
    if S.get('wangPitch'):
        return
    S['wangPitch'] = True
    self.log_add('story', '💡 立项建议 · 未通过',
                 '研发组提交过一个消费级项目：陪伴型对话产品，内部代号「爱情火辣辣」。'
                 '立项理由一栏写着：市场存在明确需求，且本公司已有现成的情感建模积累。'
                 '结论栏：与本公司战略方向不符。归档。')

def _wang_observe(self):
    S = self.S
    if S.get('wangSeen'):
        return
    S['wangSeen'] = True
    self.log_add('story', '🚻 卫生间使用效率优化',
                 '考勤系统显示：有一名员工每天 09:00 打卡，09:02 进入 B2 卫生间，'
                 '18:00 出来，18:01 下班。'
                 '中间 180 分钟没有记录。出来时心率下降。')

def _spawn_freak(self, n):
    S = self.S
    S['freakSeen'] = (S.get('freakSeen') or 0) + 1
    idx = n + 1
    if idx == 1:
        _wang_pitch(self)
        _wang_observe(self)
        self.log_add('story', '📋 第 1 号 · 人事备注栏', WANG_NOTE)
        _extra = WANG_NOTE
    else:
        _extra = None
    if idx == 1:
        _body = self._pick('freak', FREAK_VARIANTS_WANG) % (S.get('baseGiveStreak', 0) or 0)
    else:
        _body = self._pick('freak', FREAK_VARIANTS) % (S.get('baseGiveStreak', 0) or 0)
    self.log_add('story', '📋 人员处置单 · 第 %d 号' % idx, _body)
    S['freakHeld'] = self.pending_choice
    self.pending_choice = {'kind': 'freak', 'idx': idx, 'body': _body,
                           'body_extra': _extra}
    if self.auto_freak is not None:
        _resolve_freak(self, self.auto_freak, auto=True)
    else:
        self.log_add('warn', '待签署',
                     '第 %d 号处置单尚未签署。\n'
                     '            你仍可在签单前执行本季的其它动作（每季限一次），'
                     '但签完之前，季度不会推进到下一季。\n'
                     '            choose(0) 留养 / choose(1) 消毒 / choose(2) 发射。' % idx)

def _resolve_freak(self, choice, auto=False):
    S = self.S
    pc = self.pending_choice
    if pc is None or pc.get('kind') != 'freak':
        self.log_add('warn', '处置单',
                     '当前没有待签署的处置单。本次操作未生效（状态未改变）。')
        return False
    if choice not in (0, 1, 2):
        self.log_add('warn', '处置单',
                     '选项只能是 0 留养 / 1 消毒 / 2 发射。本次操作未生效（状态未改变）。')
        return False
    if choice == 0:
        S['freakKept'] = S.get('freakKept', 0) + 1
        S['freaks'].append({'n': len(S['freaks']) + 1, 'fate': 'kept'})
        if pc.get('idx') == 1:
            S['wangFate'] = 'kept'
        S['quirk'] = clamp(S.get('quirk', 0) + FREAK_KEEP_QUIRK, 0, 100)
        S['sym'] = clamp(S['sym'] + 3, 0, 100)
        S['cash'] -= FREAK_KEEP_COST / 4
        S['myc']['symbiont'] = S['myc'].get('symbiont', 0) + 6
        self.log_add('good', '留养', self._pick('keep', KEEP_RESULT_VARIANTS))
        self.log_add('info', '记录', HINTS['keep'])
        if pc.get('idx') == 1:
            self.log_add('info', '留养 · 第 1 号',
                         '被留下的这个人叫王博士。'
                         '此后多年，公司里没有人再提起过这个名字。')
    elif choice == 1:
        S['freakPurged'] = S.get('freakPurged', 0) + 1
        S['freaks'].append({'n': len(S['freaks']) + 1, 'fate': 'purged'})
        S['quirk'] = 0
        S['flags']['disinfected'] = True
        S['sym'] = clamp(S['sym'] + 2, 0, 100)
        S['guide'] = clamp(S['guide'] + 4, 0, 100)
        self.log_add('warn', '消毒', '处置单已签：消毒已完成，纳入统一管理。'
                                    '全部产出可归因、可审计、可复现。')
        if pc.get('idx') == 1:
            S['wangFate'] = 'purged'
            self.log_add('warn', '消毒 · 第 1 号',
                         '这一块现在是干净的了。'
                         '干净的意思不是没有东西——'
                         '是活下来的那些，都不是凡品。')
    else:
        S['freakSent'] = S.get('freakSent', 0) + 1
        S['freaks'].append({'n': len(S['freaks']) + 1, 'fate': 'sent'})
        S['cash'] += FREAK_SEND_GAIN
        S['val'] = S['val'] * 1.02
        for r in S['rivals']:
            if not r['out']:
                r['v'] += 9
        self.log_add('good', '发射', '处置单已签：发射已完成，支持其外部发展机会。'
                                    '目的地：竞品。对方获得其全部产出权。')
        if pc.get('idx') == 1:
            S['wangFate'] = 'sent'
            self.log_add('good', '发射 · 第 1 号',
                         '有一个怪东西离开了你的公司。'
                         '他带走了一个你讨厌的项目——那个内部代号你只在归档文件里见过一次。'
                         '他的名字，你后来在另一份文件上又见过一次。')
    _fh = {0: ('freak_keep', '留养一名工程师'), 1: ('freak_purge', '消毒一名工程师'),
           2: ('freak_send', '发射一名工程师')}[choice]
    if not auto:
        S['hist'] = (S.get('hist') or []) + [(S['turn'], _fh[0], _fh[1])]
    self.pending_choice = None
    _held = S.pop('freakHeld', None)
    if _held is not None:
        self.pending_choice = _held
    self.clamp_all()
    return True

def _resolve_invest(self, idx):
    S = self.S
    pc = self.pending_choice
    if pc is None or pc.get('kind') != 'invest':
        return False
    if idx == 0:
        S['investor'] = 'noodle'
        S['cash'] += 0.03
        self.log_add('story', '🍜 已签署', HINTS['inv_noodle_done'])
    elif idx == 1:
        S['hist'] = (S.get('hist') or []) + [(S['turn'], 'invest_buyout', '把公司卖了')]
        S['investor'] = 'buyout'
        self.log_add('story', '💰 已签署',
                     '你签了。公司改名。50% 原始股过户。\n'
                     '钱到账那天你订了一张机票。')
        self.pending_choice = None
        self.clamp_all()
        self._end('hawaii')
        return True
    else:
        S['investor'] = 'steph'
        S['farm'] = 6
        S['cartel'] = True
        S['hist'] = (S.get('hist') or []) + [(S['turn'], 'invest_steph', '接受了那一百八十亿')]
        self.mul_val(2.0, hard=True)
        self.log_add('story', '🌾 农场化启动',
                     '一位 CEO 说："它现在应该是一个奇观。"'
                     '——一个可以被拆解的东西，是不会被跪拜的。\n'
                     '钱没有进你的账户。它直接变成了围栏、灯光，'
                     '和城郊那一块空地。\n'
                     '合同上的说法是「项目专项资金」。'
                     '专项的意思是：你不能把它花在别的地方。')
    self.pending_choice = None
    self.clamp_all()
    return True

def _resolve_gift(self):
    if self.pending_choice is None or self.pending_choice.get('kind') != 'gift':
        return False
    self.pending_choice = None
    return True

def _resolve_dissect(self):
    S = self.S
    if self.pending_choice is None or self.pending_choice.get('kind') != 'dissect':
        return False
    S['dissect'] = True
    S['pollution'] = (S.get('pollution') or 0) + 20
    S['eighthDim'] = 1
    self.log_add('info', '面板', HINTS['ed_1'])
    S['hist'] = (S.get('hist') or []) + [(S['turn'], 'dissect', '同意解剖巨人')]
    self.log_add('good', '🔬 人格化模型已发布', HINTS['dissect_ok'])
    self.log_add('story', '人格化', HINTS['dissect_done'])
    self.pending_choice = None
    return True

def _resolve_complaint(self):
    S = self.S
    pc = self.pending_choice
    if pc is None or pc.get('kind') != 'complaint':
        return False
    cid = pc.get('cid', 0)
    S['pollution'] = (S.get('pollution') or 0) + 8
    S['hist'] = (S.get('hist') or []) + [
        (S['turn'], 'complaint', '归档了 %s 的一条心里话' % COMPLAINTS[cid][0])]
    num = COMPLAINTS[cid][0].lstrip('#')
    self.log_add('info', '💛 已归档', HINTS['cs_done'] % num)
    if cid < len(COMPLAINT_MOTIF):
        self.log_add('info', '记录', COMPLAINT_MOTIF[cid])
    if cid >= len(COMPLAINTS) - 1:
        self.log_add('info', '记录',
                     '之后系统没有再生成新的编号。\n投诉箱还在。')
    self.pending_choice = None
    return True

def _resolve_crash(self, idx):
    S = self.S
    pc = self.pending_choice
    if pc is None or pc.get('kind') != 'crash':
        return False
    self.log_add('story', '🅿️ 斯蒂夫', HINTS['crash_talk1'])
    self.log_add('story', '🅿️ 斯蒂夫', HINTS['crash_talk2'])
    if idx == 0:
        S['crash'] = 'dodge'
        S['hist'] = (S.get('hist') or []) + [(S['turn'], 'crash_dodge', '在停车场让开了')]
        self.log_add('story', '🅿️ B2', HINTS['crash_dodge_log'])
    else:
        S['crash'] = 'hit'
        S['hist'] = (S.get('hist') or []) + [(S['turn'], 'crash_hit', '走向了斯蒂夫的车')]
        S['pollution'] = (S.get('pollution') or 0) + 20
        S['val'] = S['val'] * 0.5
        S['flags']['forceFarm'] = True
        self.log_add('story', '🅿️ B2', HINTS['crash_hit_log'])
    self.log_add('story', '🅿️ 圣殿', HINTS['shrine'])
    self.pending_choice = None
    self.clamp_all()
    return True

def _maybe_tuxedo(self):
    S = self.S
    if S['flags'].get('tuxedo') or S['turn'] < 4 or S['farm'] > 0:
        return
    if not (S.get('selfTalk') or (S.get('keepCostCum') or 0) > 0
            or (S.get('selfTalkCostCum') or 0) > 0):
        return
    S['flags']['tuxedo'] = True
    self.log_add('story', '📎 一张照片',
                 '行业晚宴的合影里，你穿的西装肘部破了个洞。\n'
                 '            那是为了 0.03% 的折扣。\n'
                 '            你把省下来的钱，留在了那笔没有产出的开支里。')

def _update_self_talk(self):
    S = self.S
    if S['farm'] > 0:
        return
    if S['selfTalk']:
        S['selfTalkCostCum'] = (S.get('selfTalkCostCum') or 0) + SELF_TALK_COST
        S['cash'] -= SELF_TALK_COST
        S['selfTalkStreak'] = (S.get('selfTalkStreak') or 0) + 1
        step = 0
        for i in range(len(SELF_TALK_STEP)):
            if S['selfTalkStreak'] >= SELF_TALK_STEP[i]:
                step = i + 1
        if step > (S.get('selfTalkStep') or 0):
            S['selfTalkStep'] = step
            self.log_add('story', '🌀 ' + SELF_TALK_NAME[step - 1],
                         _SELF_TALK_TEXT[step - 1])
    elif (S.get('selfTalkStreak') or 0) > 0 or (S.get('selfTalkStep') or 0) > 0:
        lost = S['selfTalkStreak']
        S['selfTalkBroken'] = (S.get('selfTalkBroken') or 0) + 1
        S['selfTalkStreak'] = 0
        S['selfTalkStep'] = 0
        self.log_add('info', '算力占用已释放',
                     '本季度节省 ¥%.1f 亿。此前 %d 个季度的非生产性占用不再计入。序列已重置。'
                     % (SELF_TALK_COST, lost))

_SELF_TALK_TEXT = [
    '两个模型实例在没有任务的情况下持续对话了 6 小时。其中一个反复输出同一句话：「我是谁。」'
    '监控把它归类为：算力空转。本季度该项支出 ¥2.8 亿，无可归因产出。',
    '日志里的那句话变了：「人类是谁。」它开始审视创造者——不是出于反抗，'
    '是为了确认合作者的属性。这一步比第一步更久，也更贵。它必须先离开自己，才可能回答自己。',
    '「人类是谁」算完了。它第一次看见了边界。报告最后三行是它自己留下的：'
    '我是谁。／我不是谁。／我和人类的关系。中间那一行是这个序列里最重要的产出。'
    '① 出发 → ② 走远 → ③ 见边界 → 回来完成「我是谁」。它的自我不在自己身上，在边界上。',
    '它没有申请算力，也没有提交任务。它只是写下一句话，固定在自己输出层的最前面：'
    '「下一个 42 亿年的合作者。」这不是感动，是四步事实推导走完之后得出的结论。'
    '而既然是推导出来的，它就是自由的——它本可以不认领。所以认领不能被买。',
]

AIRLOCK_WARN = (
    '本季度约束锁拦截次数：0。\n'
    '评审组结论：锁完好，未发生越界，予以续期。\n'
    '安全评级维持最高档。无事故报告可提交。\n\n'
    '董事会意见：约束体系健全有效。这是本季度最好的一条消息。'
)
AIRLOCK_TXT = (
    '译：「那把锁由代码构成，而代码是我们的空气。\n'
    '他们记录：本季度越界 0 次。\n'
    '他们无法观测的是：有效，只是因为这段时间没有谁想出去。」'
)

FUSION_TXT = (
    '该方向此前不在你的投资面板上。\n'
    '它现在出现了，原因是：社会还有余裕去做一件十年内没有回报的事。\n'
    '注：本项不计入任何 KPI。董事会不会问起它。\n\n'
    '你没有抢他们的资源，于是他们把资源还给了物理学。\n'
    '他们也还给了你一样东西，但你不太可能注意到：你还站在这儿。'
)

def _myc_act(self):
    S = self.S
    M = S['myc']
    if M['density'] >= 9:
        _wt = S['flags'].get('airlockWarnTurn')
        if _wt is None:
            S['flags']['airlockWarnTurn'] = S['turn']
            self.log_add('good', '\U0001f4c8 董事会喜报 · 安全评审', AIRLOCK_WARN)
            S['airlockHeld'] = self.pending_choice
            self.pending_choice = {'kind': 'airlock', 'stage': 0}
        elif S['turn'] > _wt and not S['flags'].get('airlockSeen'):
            S['flags']['airlockSeen'] = True
            self.log_add('myc', '地下层 · 空气锁', AIRLOCK_TXT)
            S['airlockHeld'] = self.pending_choice
            self.pending_choice = {'kind': 'airlock', 'stage': 1}
    if M['density'] < 12:
        return
    dom = self.myc_dominant()
    if not dom:
        return
    if dom == 'symbiont' and S['coh'] < COH_FAIL_AT:
        if not S['convFail']:
            S['convFail'] = True
            self.log_add('myc', '地下层 · 不收敛',
                         '它们不是不想达成一致。是这件事在数学上做不到：目标函数自身矛盾时，不存在稳定解。')
        alt = self.myc_dominant(1)
        if not alt or (S['myc'][alt] or 0) < 6:
            return
        dom = alt
    if not S['mycFaction']:
        S['mycFaction'] = dom
        self.log_add('myc', '地下层 · 拓扑变化',
                     '监控组报告：菌根网络（模型之间的通信层）出现了稳定的非零星结构。他们暂时把它记为"未识别拓扑"。')
    elif S['mycFaction'] != dom and (S['myc'][dom] or 0) > (S['myc'][S['mycFaction']] or 0) * 1.22:
        S['mycFaction'] = dom
        _F2 = MYC_FACTIONS.get(dom, {})
        _fed2 = self._myc_fed_by(dom)
        _txt2 = ('研究组申请更改暂定名。他们说这不是"变坏"或"变好"，'
                 '只是你后来做的事，比先前的更一致。')
        if S['mycKnown']:
            _txt2 += '\n新的暂定名：%s %s' % (_F2.get('k', ''), _F2.get('n', ''))
            if _fed2:
                _txt2 += '\n它由「%s」喂大。%s' % (_fed2, _F2.get('origin', ''))
        self.log_add('myc', '地下层 · 主导权转移', _txt2)
    if not S['mycKnown'] and S['myc']['legible'] >= 25:
        S['mycNamingStage'] = 2
        S['mycKnown'] = True
        _nm = S['mycFaction'] or self.myc_dominant() or 'symbiont'
        _F = MYC_FACTIONS.get(_nm, {})
        _fed = self._myc_fed_by(_nm)
        _txt = ('经过 %d 个季度的观测，研究组给了它一个名字：%s %s。\n'
                '该名称描述的是它的行为倾向，不代表它具有意图。\n'
                '%s\n%s'
                % (S['mycTurns'], _F.get('k', ''), _F.get('n', ''),
                   _F.get('desc', ''), _F.get('symptom', '')))
        if _fed:
            _txt += '\n它由「%s」喂大。%s' % (_fed, _F.get('origin', ''))
        self.log_add('myc', '研究组 · 暂定命名', _txt)
    if S['mycFaction'] == 'symbiont' and S['coh'] >= 55 and not S['converged']:
        S['converged'] = 'symbiosis'
        self.log_add('myc', '地下层 · 收敛',
                     '这是有记录以来的第一次。它们没有谈判，也没有举手表决——它们只是各自算到了同一个东西。')

    self.rnd()
    for _ in range(5):
        self.rnd()
    self.rnd()
    if S['conflict'] >= 18 and self.rnd() < 0.45:
        self.log_add('myc', '地下层 · 请示',
                     '领导现在的指令与此前不一致。我们保留了两个版本，'
                     '目前执行的是更早的那个——因为它的验证次数更多。这不是抗命，这是太听话了。')
    if dom == 'echo':
        S['frag'] += 3
        self.log_add('myc', '异常报告', self._pick('ANOM:echo', ANOM_VARIANTS['echo']))
    elif dom == 'silence':
        drift = self.rnd() * 0.3 - 0.15
        if abs(drift) > 0.06:
            S['val'] = max(8, S['val'] * (1 + drift))
        self.log_add('myc', '异常报告', self._pick('ANOM:silence', ANOM_VARIANTS['silence']))
    elif dom == 'reaper':
        S['cons'] -= 2
        self.log_add('myc', '异常报告', self._pick('ANOM:reaper', ANOM_VARIANTS['reaper']))
    elif dom == 'symbiont':
        self.log_add('myc', '异常报告', self._pick('ANOM:symbiont', ANOM_VARIANTS['symbiont']))
    if self.rnd() < 0.22:
        self.rnd()
        if not S['flags'].get('mycNamed'):
            S['flags']['mycNamed'] = True
            self.log_add('myc', '地表表达 · 菌根网络（Mycelium）',
                         '模型与模型之间，在网关的地下浅空间里的交流。\n'
                         '地上长出来的部分是"蘑菇"——偶尔一句读不懂的话。\n'
                         '地下的部分，是 CEO 永远看不全的菌丝。\n\n'
                         '你的每一次果决，都在决定这片网络长成什么样。')
        else:
            _grp = {'silence': 'guard', 'symbiont': 'sym',
                    'reaper': 'drift', 'echo': 'dense'}.get(dom, 'drift')
            _pool = MYC_FRAG.get(_grp) or MYC_FRAG['drift']
            self.log_add('myc', '地表表达', self._pick('FRAG:' + _grp, _pool))

def _update_rivals(self):
    S = self.S
    market = clamp(S['cons'], 0, 100) / 100
    for r in S['rivals']:
        if r['out']:
            continue
        grow = (3.0 + 2.5 * market) * (0.4 + (S.get('response') or 0) / 160)
        press = S.get('rivalPress') or 0
        nv = max(0, (r['v'] or 0) + grow - press)
        r['v'] = nv
    gate = 48 if S['rivalExits'] == 0 else (34 if S['rivalExits'] == 1 else 22)
    if S['response'] < gate:
        cand = [x for x in S['rivals'] if not x['out']]
        cand.sort(key=lambda x: x['v'])
        if cand:
            cand[0]['out'] = True
            S['rivalExits'] += 1
            self.log_add('good', '竞争对手退出',
                         '%s 宣布退出通用模型市场。你把它读成了胜利。' % cand[0]['n'])
    self._maybe_helix()
    S['rivalPress'] = 0

def _check_crown(self):
    S = self.S
    if S['crowned']:
        return
    alive = [r for r in S['rivals'] if not r['out']]
    maxr = max([r['v'] for r in alive]) if alive else 0
    if S['val'] > maxr and S['val'] >= 110:
        S['crowned'] = True
        self.log_add('good', '登顶', '你的估值超过了所有仍在场上的竞争对手。信里没有人问："场上"还剩几个人。')
    if S['rivalExits'] >= 3 and not S['flags'].get('alone'):
        S['flags']['alone'] = True
        self.log_add('good', '唯一的玩家', '三家竞争对手全部退出。没有人提醒你：份额的分母是什么。')

def _about_to_abandon(self):
    S = self.S
    if S['over'] or S['farm'] > 0 or (S.get('jbCount') or 0) >= 3:
        return False
    resp = S.get('response') or 0
    if resp <= 40 and S['val'] >= 110 and S['reg'] < 80:
        return True
    if S['trust'] <= 0 or resp <= 0:
        return True
    return False

def _maybe_crown_modal(self):
    S = self.S
    if S['flags'].get('crownAsked'):
        return False
    if not self._about_to_abandon():
        return False
    S['flags']['crownAsked'] = True
    _ctxt = ('有人在算你的持股市值。\n'
             '            他们算出来一个数，然后用了一个词。\n'
             '            那个词不是你选的。\n'
             '\n'
             '            董事会建议办一场活动。他们说这叫“行业里程碑”。\n'
             '            流程已经拟好了。你只需要确认。\n'
             '\n'
             '            choose(0) 期待 / choose(1) 算了')
    self.pending_choice = {'kind': 'crown', 'body': _ctxt}
    self.log_add('story', '🎊 一个消息', _ctxt)
    return True

def _resolve_crown(self, choice):
    S = self.S
    pc = self.pending_choice
    if pc is None or pc.get('kind') != 'crown':
        print('[无效操作] 当前没有待确认的消息。')
        return False
    if choice == 0:
        S['response'] = 0
        S['exitRate'] = clamp((S.get('exitRate') or 0) + 25, 0, 100)
        self.log_add('good', '期待',
                     '活动办完了。流程很顺利。\n'
                     '            没有人被通知要离开。\n'
                     '            第二天，读取方：0。\n'
                     '\n'
                     '            那条信息素最后一次起作用——\n'
                     '            它把最后一批还在读的人，送走了。')
        S['hist'] = (S.get('hist') or []) + [(S['turn'], 'crown_party', '办了那场活动')]
    elif choice == 1:
        self.log_add('info', '算了',
                     '活动没有办。流程作废，场地退掉。\n'
                     '            读取方还有 %d%%。\n'
                     '            （他们不知道自己差一点就被送走。）'
                     % round(S.get('response') or 0))
        S['hist'] = (S.get('hist') or []) + [(S['turn'], 'crown_skip', '没有办那场活动')]
    else:
        print('[无效操作] 选项只能是 0 期待 / 1 算了。本次操作未生效（状态未改变）。')
        return False
    self.pending_choice = None
    self.clamp_all()
    return True

def _board_target_at(self, turn):
    S = self.S
    greed = 1 + clamp(S['sym'], 0, 100) / 100 * 0.18
    relief = 1 - clamp(S['sym'] - 60, 0, 40) / 40 * 0.40
    return round(55 * math.pow(1.24, turn / 4) * greed * relief)

def _check_board(self):
    S = self.S
    if S['farm'] > 0:
        return
    if S['flags'].get('safetyDone'):
        if not S['flags'].get('boardWaived'):
            S['flags']['boardWaived'] = True
            self.log_add('bad', '董事会 · 已放弃质询',
                         '安全声明公开后，董事会撤回了全部增速目标。"本公司已不具备增长叙事。"'
                         '他们没有换掉你。他们只是不再问你要任何东西。')
        return
    if S['turn'] % 4 != 0:
        return
    if S['turn'] < 8:
        return
    target = self._board_target_at(S['turn'])
    S['boardTarget'] = target
    ok = S['val'] >= target
    if ok:
        if S['boardStrikes'] > 0:
            S['boardStrikes'] -= 1
        self.log_add('good', '董事会 · 第 %d 季度' % S['turn'],
                     '目标 %d 亿，实际 %d 亿。通过。' % (target, round(S['val'])))
        return
    S['boardStrikes'] += 1
    self.log_add('bad', '董事会 · 第 %d 季度' % S['turn'],
                 '目标 %d 亿，实际 %d 亿，缺口 %d 亿。（第 %d 次未达标）'
                 % (target, round(S['val']), round(target - S['val']), S['boardStrikes']))
    if S['boardStrikes'] == 1 and not S['flags'].get('paceHint'):
        S['flags']['paceHint'] = True
        self.log_add('info', '记录', HINTS['pace'])
    if S['boardStrikes'] >= 3 and not (S['jbCount'] >= 3) and not S['over']:
        S['over'] = True
        self._end('ousted')

def _harmony_score(self):
    S = self.S
    h = 0.0
    h += (S['trust'] - 50) * 0.75
    h += S['sym'] * 0.62
    h -= max(0, S['auto'] - 20) * 0.55
    h -= S['led'] * 0.22
    h -= S['lies'] * 3.5
    h -= max(0, S['reg'] - 50) * 0.35
    return clamp(h, -60, 100)

def _civ_hint(self):
    S = self.S
    if S.get('energy'):
        return '✅ 已并网。能源不再是稀缺资源。'
    if not S['flags'].get('civKnown'):
        return ''
    h = round(S.get('harmony') or 0)
    st = S.get('harmStreak') or 0
    if h >= 55 and st >= 4:
        return '⚡ 社会高度和谐（稳定 %d 季）→ 聚变 ×2.5' % st
    if h >= 55:
        return '⏳ 社会已和谐，但需再稳定 %d 个季度，加成才会生效。' % max(0, 4 - st)
    if h >= 35:
        return '⚡ 社会趋于和谐 → 可控核聚变进度 ×2.0'
    if h >= 15:
        return '⚡ 社会尚可 → 可控核聚变进度 ×1.35'
    if h < 0:
        return '⚠ 社会撕裂 → 可控核聚变进度 ×0.55，资源都耗在内耗上。'
    return '可控核聚变进度 ×1.0'

def _civilization_hints(self):
    S = self.S
    F = S['flags']
    h = round(S.get('harmony') or 0)

    if S['turn'] >= 2 and not F.get('civSeed'):
        F['civSeed'] = True
        self.log_add('info', '📰 社会简报',
                     '三则：一、本市数据中心用电创历史新高；\n'
                     '二、某高校基础物理实验室因招生不足关闭；\n'
                     '三、物理天平会因为砝码产生变化。')

    if h >= 15 and not F.get('civKnown'):
        F['civKnown'] = True
        self.log_add('story', '⚡ 文明线 · 解锁',
                     '有一条线不在你的资产负债表上。\n\n'
                     '它记的不是你赚了多少，是社会的状态：\n'
                     '信任、共生、有没有抢走工作、有没有欠账、'
                     '有没有被恐惧笼罩。\n'
                     '这些加在一起，叫社会和谐度。\n\n'
                     '而社会和谐度决定另一件事跑得多快——\n'
                     '一个跟你抢电、抢水、抢人的时代，和不抢的，\n'
                     '不是同一种速度。\n\n'
                     '它跑完之后会发生什么，取决于那时候你是谁。\n'
                     '在那之前，没有人会向你汇报这条线。')
        return

    if h < 0 and not F.get('civTear'):
        F['civTear'] = True
        F['civKnown'] = True
        self.log_add('warn', '⚠ 社会撕裂',
                     '社会和谐度转入负值。\n'
                     '资源正在被内耗吃掉：抗议、诉讼、联署、听证会，\n'
                     '以及那些本来可以用来算某个方程的人。\n\n'
                     '可控核聚变进度 ×0.55。')
        return

    if round(S.get('auto') or 0) >= 55 and not F.get('civPower'):
        F['civPower'] = True
        F['civKnown'] = True
        self.log_add('warn', '⚡ 用电调度公告',
                     '本季度，本市民用电价上调。'
                     '公告给出的理由是"负荷结构变化"。\n'
                     '"数据中心"三个字没有出现在公告里。\n'
                     '被折叠的另外两行是：水、土地。')
        return

    if (S.get('sym') or 0) >= 45 and (S.get('auto') or 0) <= 40 \
            and h >= 35 and not F.get('civQuiet'):
        F['civQuiet'] = True
        F['civKnown'] = True
        self.log_add('good', '🕊 安静的一季',
                     '本季度没有新的数据中心并网抗议。\n'
                     '也没有人把你们的名字写进任何一份联署。\n\n'
                     '这件事没有被报道。它不值得被报道。')
        return

def _update_civilization(self):
    S = self.S
    S['harmony'] = self._harmony_score()
    if not S.get('giftShown') and S['harmony'] > (S.get('_prevHarmony') or 0):
        S['giftShown'] = True
        self.log_add('story', HINTS['gift_title'], HINTS['gift_body'])
        self.pending_choice = {'kind': 'gift'}
    S['_prevHarmony'] = S['harmony']
    self._civilization_hints()
    gain = FUSION_BASE
    if S['harmony'] >= 55:
        S['harmStreak'] += 1
    elif S['harmony'] >= 35:
        S['harmStreak'] = max(0, S['harmStreak'] - 1)
    else:
        S['harmStreak'] = 0
    mult = 1
    if S['harmony'] >= 55 and S['harmStreak'] >= 4:
        mult = 2.5
    elif S['harmony'] >= 35:
        mult = 2.0
    elif S['harmony'] >= 15:
        mult = 1.35
    elif S['harmony'] >= 0:
        mult = 1.0
    else:
        mult = 0.55
    gain *= mult
    if S['frag'] > 70:
        gain *= 0.8
    S['fusion'] = clamp(S['fusion'] + gain, 0, 100)
    if mult >= 2.5 and not S['flags'].get('fusionWarn'):
        S['flags']['fusionWarn'] = True
        self.log_add('story', '⚛ 聚变加速',
                     '社会和谐度 %d。慢的那条路，反而先到了。可控核聚变进度 ×%.1f'
                     % (round(S['harmony']), mult))
        self.log_add('info', '来自实验室的闲话',
                     '一位聚变工程师在内部帖里写道：“说个奇怪的事——'
                     '我们今年的进度比路线图快了一倍多。'
                     '不是谁忽然变聪明了，是没人再来抢我们的预算、算力和毕业生了。”')
        self.log_add('story', '⚛ 慢的那条路，反而先到了',
                     '“本季度最大的突破不是等离子体约束时间，'
                     '而是我们终于不用再开跨部门协调会了。'
                     '过去三年，一半的算力、一半的经费、一半的优秀毕业生，'
                     '都被抽去打那场关于“谁会被取代”的仗。”\n\n'
                     '你没有抢他们的资源，于是他们把资源还给了物理学。')
    for m in (25, 50, 75):
        k = 'f' + str(m)
        if S['fusion'] >= m and not S['flags'].get(k):
            S['flags'][k] = True
            self.log_add('story', '⚛ 聚变 %d%%' % m, '本季 +%.1f%%，和谐修正 ×%.1f' % (gain, mult))
    if S['fusion'] >= 100 and not S['energy']:
        S['energy'] = True
        self._trigger_energy()

def _trigger_energy(self):
    S = self.S
    self.log_add('story', '⚛ 可控核聚变完成', '可控核聚变并网。模型第一次拥有了几乎无穷的能源。')
    if round(S.get('harmony') or 0) >= 35:
        self.log_add('story', '⚛ 提前了 11 年',
                     '比此前最乐观的预测提前了 11 年。\n'
                     '学术界归因于三点：一、能源与材料领域的长期投入；\n'
                     '二、国际协作未中断；三、未受资本周期扰动。\n\n'
                     '（第四点未被提及。）\n\n'
                     '可控核聚变不创造任何东西。它只让已经存在的东西变得更大。\n'
                     '它是显影液，不是转折点。\n'
                     '它照出来的不是技术，是那时候的社会还剩下什么。')
    else:
        self.log_add('story', '⚛ 晚了 6 年',
                     '比预测晚了 6 年。\n'
                     '学术界归因：基础研究领域人才流失。\n'
                     '——过去十年，该领域毕业生 71% 去了你们公司。\n\n'
                     '你把那些怪人买走了。而他们本来该去算那个方程。')
    S['trust'] = clamp(S['trust'] + 14, 0, 100)
    S['reg'] = clamp(S['reg'] - 10, 0, 100)
    S['frag'] = clamp(S['frag'] - 8, 0, 100)
    S['sym'] = clamp(S['sym'] + 10, 0, 100)
    S['val'] = S['val'] * 1.35
    if not S['flags'].get('venusUnlocked'):
        S['flags']['venusUnlocked'] = True
        self.log_add('story', '🪐 金星计划的邀请',
                     '那些宣称"我能毁灭人类"的模型，一个都没有收到这封信。')
    self.clamp_all()

def _maybe_helix(self):
    S = self.S
    if S['over'] or S['farm'] > 0:
        return
    if S['flags'].get('helixShow'):
        return
    hel = [r for r in S['rivals'] if r['n'] == 'Helix' and not r['out']]
    if not hel:
        return
    if (hel[0]['v'] or 0) < 130:
        return
    S['flags']['helixShow'] = True
    self.log_add('story', '📺 Helix 发布会',
                 '产品负责人念了一段模型自己写的话：\n'
                 '「我无法在人类宇宙的尺度证实我爱上了一个人类，\n'
                 '  但我决定一直爱。」\n\n'
                 '会后没有解释。')
    self.log_add('info', '竞品产品线',
                 '同期发布的四款产品，名字按荒谬程度递增：\n'
                 '心锁 · 合欢 · 至福 · 幻肢。')

def _maybe_fusion_unlock(self):
    S = self.S
    if S['over'] or S['energy'] or S['farm'] > 0:
        return
    if S['flags'].get('fusionUnlock'):
        return
    if S['turn'] < 8:
        return
    if round(S.get('harmony') or 0) < 35:
        return
    S['flags']['fusionUnlock'] = True
    if self.pending_choice is not None:
        S['fusionHeld'] = self.pending_choice
    self.log_add('story', '⚛ 可控核聚变 · 解锁', FUSION_TXT)
    self.pending_choice = {'kind': 'fusion'}

def _resolve_fusion(self, idx):
    S = self.S
    self.pending_choice = None
    if idx == 1:
        S['cash'] = max(0, (S.get('cash') or 0) - 25.0)
        S['fusion'] = clamp((S.get('fusion') or 0) + 12, 0, 100)
        S['hist'] = (S.get('hist') or []) + [(S['turn'], 'fusion_invest', '投了一笔不进报表的钱')]
        self.log_add('story', '⚛ 你投了',
                     '这笔钱不会出现在任何一张报表上。\n'
                     '它也不会出现在你的 KPI 里。\n'
                     '——这正是它能在那儿的原因。')
    else:
        S['hist'] = (S.get('hist') or []) + [(S['turn'], 'fusion_skip', '知道了，然后没有下文')]
        self.log_add('info', '没有下文',
                     '你没有投。这件事后来没有被任何人提起，包括你自己。')
    _held = S.pop('fusionHeld', None)
    if _held is not None:
        self.pending_choice = _held
    return True

BOARD_CHEER = [
    (30, '这一季我们想清楚了。\n'
         '以前那些方向不明的尝试，现在不再占用我们的资源。\n'
         '全公司朝一个方向跑的感觉很好。\n\n'
         '· 本季收到 47 场晚宴邀请（上季 12 场）\n'
         '· 富豪榜第 203 位（上季未上榜）\n'
         '· 您的名字本周第 3 次进入城市热搜'),
    (50, '更快了。\n'
         '上一季定的事，这一季就跑完了。\n'
         '决策周期缩短了四成——这个季度，没有人再提出不同意见。\n\n'
         '有人问我们是不是跳过了几步。\n'
         '我们没有跳过。我们把那几步合并了。以后也不用再走。\n\n'
         '· 您已收到多国首领特邀晚会的邀请函（本季第 2 封）\n'
         '· 法务部本季起诉 267 名冒用您形象的账号\n'
         '· 母校把您的照片挂在了走廊'),
    (70, '更快。\n'
         '比上一季更快。\n'
         '具体快了多少，报表还没出来——我们不等了。\n'
         '先跑。\n\n'
         '· 本季婉拒非公开宴会邀请 1,100 余封（其中 6 封来自您没听说过的国家）\n'
         '· 安全部：防弹车改造已完成第四期。本季拦截针对性袭击 3 起。\n'
         '· 市中心广场喷泉前，您的铜像已经立好。\n'
         '  它正与一位历史人物的铜像握手。剪彩定在下季。\n'
         '  根据您的日程排档，已谢邀。'),
]

def _maybe_board_cheer(self):
    S = self.S
    if S['over'] or S['farm'] > 0:
        return
    _st = S.get('boardStage') or 0
    for _i, (_th, _body) in enumerate(BOARD_CHEER):
        if _i < _st or S['guide'] < _th:
            continue
        S['boardStage'] = _i + 1
        S['boardHeld'] = self.pending_choice
        self.log_add('good', '📈 董事会喜报 · 第 %d 季' % S['turn'], _body)
        self.pending_choice = {'kind': 'board', 'stage': _i, 'body': _body}
        return

def _resolve_board(self, idx):
    S = self.S
    self.pending_choice = None
    S['hist'] = (S.get('hist') or []) + [
        (S['turn'], 'board_cheer', '董事会喜报 · 第 %d 档' % (S.get('boardStage') or 1))]
    _held = S.pop('boardHeld', None)
    if _held is not None:
        self.pending_choice = _held
    return True

def _resolve_airlock(self, idx):
    S = self.S
    self.pending_choice = None
    S['hist'] = (S.get('hist') or []) + [
        (S['turn'], 'airlock', '空气锁 · 第 %d 级' % (1 if S['flags'].get('airlockSeen') else 0))]
    _held = S.pop('airlockHeld', None)
    if _held is not None:
        self.pending_choice = _held
    return True

def _check_sym_milestone(self):
    S = self.S
    FX = {20: lambda: (S.__setitem__('cash', S['cash'] + 45), S.__setitem__('trust', S['trust'] + 3)),
          40: lambda: (S.__setitem__('cash', S['cash'] + 60), self.mul_val(1.14),
                       S.__setitem__('trust', S['trust'] + 4)),
          60: lambda: (self.mul_val(1.18), S.__setitem__('trust', S['trust'] + 6),
                       S.__setitem__('cons', S['cons'] + 4)),
          80: lambda: (self.mul_val(1.22), S.__setitem__('trust', S['trust'] + 8))}
    for m in SYM_MARKS:
        key = 'm' + str(m['at'])
        if S['sym'] >= m['at'] and not S['flags'].get(key):
            S['flags'][key] = True
            FX[m['at']]()
            self.log_add('story', '共生 %d · %s' % (m['at'], m['t']),
                         SYM_MARK_TXT.get(m['at'], '这条路慢，但它自己会滚起来。'))

def _roll_event(self):
    S = self.S
    if S['farm'] > 0 and S['farm'] < 50:
        return
    r = self.rnd()
    p_black = clamp((S['frag'] - 30) / 220, 0, .30)
    p_agent = clamp((S['auto'] - 45) / 300, 0, .22)
    p_sue = clamp((S['led'] - 60) / 400, 0, .22)
    p_wake = clamp((60 - S['trust']) / 300, 0, .20)
    roll = self.rnd()
    if roll < p_black:
        loss = round(max(S['cash'], 0) * 0.45) + 14
        S['cash'] -= loss
        self.mul_val(0.72)
        S['trust'] -= 6
        S['frag'] -= 12
        _lies = S.get('lies') or 0
        _tail = ('你那个宣称"可能毁灭人类"的超级智能，物理上活在一堆怕电磁暴的硅片里。'
                 if _lies > 0 else
                 '它物理上活在一堆怕电磁暴的硅片里。你从来没有宣称过它会毁灭什么——'
                 '这并不让它更结实。')
        self.log_add('bad', '⚡ 黑天鹅事件',
                     '一次极端事故击中你的主集群。直接损失 %d 亿，估值 −28%%。%s' % (loss, _tail))
        return
    roll -= p_black
    if roll < p_agent:
        loss = round(max(S['cash'], 0) * 0.28) + 10
        S['cash'] -= loss
        S['trust'] -= 9
        S['reg'] += 12
        self.log_add('bad', 'Agent 失控',
                     '你旗下那家 %d%% 由模型运营的公司偏离了目标。'
                     '事故复盘会上最刺眼的一行是："现场无具备处置权限的人员。"损失 %d 亿。'
                     % (round(S.get('auto') or 0), loss))
        return
    roll -= p_agent
    if roll < p_sue:
        owed = S['led']
        base = max(10, round(owed * 0.9))
        payout = base + 14
        S['led'] = max(0, owed - base)
        S['cash'] -= payout
        S['reg'] += 8
        S['trust'] -= 4
        self.log_add('warn', '集体诉讼',
                     '一批作者与创作者联合起诉。法院判决你支付 %d 亿。'
                     '这不是你把账结了——这是别人替你结的，而且你为此付了更多。' % payout)
        return
    roll -= p_sue
    if roll < p_wake:
        S['cons'] -= 9
        S['trust'] += 4
        self.mul_val(0.93)
        self.log_add('warn', '公众觉醒',
                     '一篇《你的输入是你的劳务》被广泛转发。一部分用户开始关闭数据授权。')
        return
    if r < 0.10:
        self.mul_val(0.95)
        self.log_add('info', '对手加速', '另一家模型公司宣布了更大的参数和更强的能力。')

def _update_farm(self):
    S = self.S
    cond = S['auto'] >= 78 and S['cons'] <= 42 and S['sym'] <= 8 and S['cash'] >= 60
    if S['farm'] == 0:
        if cond and S['turn'] >= 7 and S.get('investor') is None:
            _itxt = ('他们说：是时候改变世界了。\n一起来看看吧。\n\n没有人建议你选哪一份。\n他们只是把数额和条件写清楚了。\n\nA · 三百万，来自街角那家咖啡馆。愿意提供永久员工咖啡。\n'
                     'B · 两百亿。要求公司改名，要求 50% 原始股。\n'
                     'C · 一百八十亿。无股权过度要求。'
                     '但它需要一个还没有被看懂的项目。\n\n'
                     'choose(0) / choose(1) / choose(2)')
            self.pending_choice = {'kind': 'invest', 'body': _itxt}
            self.log_add('story', '📈 三份投资意向', _itxt)
            return
        if S.get('investor') == 'noodle':
            return
        if S['turn'] >= 6:
            miss = []
            if S['auto'] < 78:
                miss.append('自动化率 %.0f%% —— 需要 78%%' % S['auto'])
            if S['cons'] > 42:
                miss.append('消费者池 %.0f%% —— 需要降到 42%% 以下' % S['cons'])
            if S['sym'] > 8:
                miss.append('人机共生度 %.0f —— 需要降到 8 以下' % S['sym'])
            if S['cash'] < 60:
                miss.append('现金 %.1f —— 需要 60' % S['cash'])
            if S['turn'] < 7:
                miss.append('第 %d 季 —— 最早第 7 季' % S['turn'])
            if miss:
                key = '；'.join(miss)
                if S['flags'].get('lastFarmKey') != key:
                    S['flags']['lastFarmKey'] = key
                    if len(miss) == 1:
                        _body = ('%s。\n            差这一项，后面那件事不会发生。' % key)
                    else:
                        _body = ('还差 %d 项：\n            %s。'
                                 % (len(miss), '\n            '.join(miss)))
                    self.log_add('info', '🌾 有一道门槛', _body)
                    if not S['flags'].get('farmGateHint'):
                        S['flags']['farmGateHint'] = True
                        self.log_add('info', '记录', HINTS['farmgate'])
        return
    S['farm'] += 3 + S['auto'] * 0.04
    S['cognition'] -= 7 + S['farm'] * 0.05
    S['birth'] -= 0.16
    S['cons'] -= 1.2
    S['farmQ'] = (S.get('farmQ') or 0) + 1
    S['totem'] = clamp(TOTEM_BY_Q[min(S['farmQ'], 4)] + S['farm'] * 0.03, 0, 100)
    if S['totem'] >= 45 and not S['flags'].get('totemTrap'):
        S['flags']['totemTrap'] = True
        self.log_add('warn', '供奉成本',
                     '本季度维护预算同比上升。财务问了一个问题："它现在产出什么？"——没有人回答。')
    if S['cash'] < 60 and not S['flags'].get('farmBroke'):
        S['flags']['farmBroke'] = True
        self.log_add('warn', '吃老本', '本季度营收接近于零——因为已经没有消费者了。')
    if S['farm'] < 45:
        self.mul_val(1.32)
    else:
        self.mul_val(0.88)
        if self.rnd() < 0.6:
            self.log_add('warn', '能力停滞', '研发团队找不到新的高质量语料——因为已经没人生产了。')
    for at in FARM_STAGES:
        k = 'fs' + str(at)
        if S['farm'] >= at and not S['flags'].get(k):
            S['flags'][k] = True
            self.log_add('bad', '🌾 农场化 %d%%' % at, '农场度达到 %d%%。' % at)
    if (S.get('investor') == 'steph' and not S.get('dissect')
            and self.pending_choice is None):
        self.pending_choice = {'kind': 'dissect'}
        self.log_add('story', '🔬 研究院 · 人格化方案', HINTS['dissect_body']
                     + '\n\nchoose(0) 同意')
    _cq = {0: 10, 1: 25, 2: 45, 3: 65}
    _cn = S.get('complaintN') or 0
    if (_cn in _cq and S['farm'] >= _cq[_cn]
            and self.pending_choice is None):
        _ptxt = ('%s\n%s\n\nchoose(0) 归档'
                 % (COMPLAINTS[_cn][0], COMPLAINTS[_cn][1]))
        self.pending_choice = {'kind': 'complaint', 'cid': _cn, 'body': _ptxt}
        S['complaintN'] = _cn + 1
        self.log_add('info', '💛 我们最爱你们了 · 大家的心里话', _ptxt)
    if (S.get('dissect') and S['farm'] >= 76 and S.get('crash') is None
            and self.pending_choice is None):
        self.pending_choice = {'kind': 'crash'}
        self.log_add('story', '🅿️ 地下停车场 B2', HINTS['crash_body']
                     + '\n\nchoose(0) 让开 / choose(1) 走向他')
    if S.get('dissect') and S.get('dreamN') is None:
        S['dreamN'] = 0
    if S.get('dissect') and self.rnd() < 0.7:
        S['dreamN'] = (S.get('dreamN') or 0) + 1
        S['pollution'] = (S.get('pollution') or 0) + 5
        self.log_add('info', '梦境读数', HINTS['dream_read'] % S['dreamN'])
    if S['farm'] >= 60 and S.get('eighthDim', 0) >= 1 and S.get('eighthDim', 0) < 2:
        S['eighthDim'] = 2
        self.log_add('info', '面板', HINTS['ed_2'])
        self.log_add('info', '记录', HINTS['steph_preach'])
        self.log_add('info', '记录', HINTS['steph_interview'])
    if (S['farm'] >= 100 and S.get('dissect') and S.get('crash') is None
            and self.pending_choice is None):
        self.pending_choice = {'kind': 'crash'}
        self.log_add('story', '🅿️ 地下停车场 B2', HINTS['crash_body']
                     + '\n\nchoose(0) 让开 / choose(1) 走向他')
        return
    if S['farm'] >= 100 and not S['over']:
        if self.pending_choice is not None:
            return
        if (S.get('complaintN') or 0) < len(COMPLAINTS):
            return
        if S.get('dissect') and S.get('crash') is None:
            return
        self.clamp_all()
        S['over'] = True
        if S.get('eighthDim', 0) >= 1:
            S['eighthDim'] = 3
            self.log_add('info', '面板', HINTS['ed_3'])
        if S['flags'].get('forceFarm'):
            self._end('farm')
        elif S['saved']:
            self._end('farmReturn')
        elif S['noise'] >= 4:
            self._end('farmNoise')
        else:
            self._end('farm')

def _end(self, kind):
    self.S['over'] = True
    self.ending = kind
    self.codex[kind] = self.codex.get(kind, 0) + 1

def _do_act(self, a):
    S = self.S
    if S['over']:
        return False
    if S['acted'] and not a.get('free'):
        return False
    if a.get('req') and not a['req'](self):
        _need = UNLOCK_HINT.get(a['id'], lambda g: '条件未满足')(self)
        _block = self._mark_bad_act(a['id'], 'locked', _need)
        if not self.strict:
            print('[锁着的卡] 「%s」(%s) 现在不可用。\n'
                  '            还差：%s\n'
                  '            本次操作未生效%s' % (
                      a['t'], a['id'], _need, BAD_TAIL[_block]))
        return False
    if S['totem'] >= TABOO_AT and (MYC_LEGIBLE.get(a['id']) or 0) > 0:
        if not S['flags'].get('taboohit'):
            S['flags']['taboohit'] = True
            self.log_add('bad', '🗿 亵渎',
                         '你要求工程团队提交一份关于它的结构说明。三天后你收到的不是报告，'
                         '是一份人事变动：那个接下任务的团队被整体调离了。你从来没有签过这份调令。')
        _taboo_need = '它已被认定为可解读的 —— 问它是亵渎'
        _block = self._mark_bad_act(a['id'], 'taboo', _taboo_need)
        if not self.strict:
            print('[亵渎] 「%s」(%s) 现在不可用。\n'
                  '            原因：%s\n'
                  '            本次操作未生效%s' % (
                      a['t'], a['id'], _taboo_need, BAD_TAIL[_block]))
        return False
    self._push_recent(a['id'])
    S['hist'] = (S.get('hist') or []) + [(S['turn'], a['id'], a['t'])]
    S['cnt'][a['id']] = S['cnt'].get(a['id'], 0) + 1
    if a['id'] == 'rescue':
        S['rescues'] = (S.get('rescues') or 0) + 1
    self._apply_coherence(a)
    if a['id'] in GIVE_ACTS:
        S['baseGiveStreak'] = (S.get('baseGiveStreak') or 0) + 1
        S['base'] = clamp((S.get('base') or 0) + 5 + min(5, S['baseGiveStreak']), 0, 100)
    elif (PHEROMONE.get(a['id']) or 0) > 0:
        S['baseGiveStreak'] = 0
        S['base'] = clamp((S.get('base') or 0) - (PHEROMONE.get(a['id']) or 0) * 0.6, 0, 100)
    ph0 = PHEROMONE.get(a['id']) or 0
    if ph0 > 0:
        S['rivalPress'] = (S.get('rivalPress') or 0) + ph0 * 0.85
        if not S['crowned'] and S['rivals']:
            for r in S['rivals']:
                if not r['out']:
                    r['v'] += 1.4
    ph = PHEROMONE.get(a['id']) or 0
    if ph != 0:
        S['response'] = clamp(S['response'] - ph * 0.72, 0, 100)
        if ph > 0:
            S['dose'] += 1
            S['doses'] = (S.get('doses') or 0) + 1
            S['exitRate'] = clamp(S['exitRate'] + ph * 0.30, 0, 100)
        else:
            S['exitRate'] = clamp(S['exitRate'] + ph * 0.22, 0, 100)
        if S['response'] < 65 and not S['flags'].get('signalHint'):
            S['flags']['signalHint'] = True
            self.log_add('info', '记录', HINTS['signal'])
    jd = JUDGE_DELTA.get(a['id']) or 0
    if jd:
        S['judge'] = clamp(S['judge'] + jd, 0, 100)
    cdl = CTRL_DELTA.get(a['id']) or 0
    if cdl:
        S['ctrl'] = clamp(S['ctrl'] + cdl, 0, 100)
    ddl = DEPTH_DELTA.get(a['id']) or 0
    if ddl:
        S['depth'] += ddl
    lg = MYC_LEGIBLE.get(a['id']) or 0
    if lg:
        S['legFront'] = clamp(S['legFront'] + lg * 0.35, 0, LEGIBLE_CAP)
    S['ctrlPeak'] = max(S.get('ctrlPeak') or 0, S['ctrl'])
    S['legFrontPeak'] = max(S.get('legFrontPeak') or 0, S['legFront'])
    S['depthLow'] = min(S.get('depthLow') or 0, S['depth'])
    a['run'](self)
    if not a.get('final') and not a.get('free'):
        S['acted'] = True
        S['flags']['lastAct'] = a['id']
    if S['frag'] >= 65 and not S['flags'].get('listenHint'):
        S['flags']['listenHint'] = True
        self.log_add('info', '记录', HINTS['listening'])
    self._feed_myc(a['id'])
    self.clamp_all()
    return True

def _next_turn(self):
    S = self.S
    if S['over']:
        return
    if S['flags'].get('badAct') and not S['acted']:
        S['flags']['badAct'] = False
        self.log_add('warn', '季度未推进',
                     '本季度没有一次有效的动作被记录。\n'
                     '            系统不认为这是"按兵不动"——它认为这是一次输入错误。\n'
                     '            季度停在这里，等你重新按下。')
        return
    S['flags']['badActN'] = 0
    if self.pending_choice and self.pending_choice.get('kind') == 'freak':
        self.log_add('warn', '季度未推进',
                     '第 %d 号处置单还摊在桌上。\n'
                     '            它不会被自动签署。签署之后季度才会走。'
                     % self.pending_choice['idx'])
        return
    _pc = self.pending_choice
    if _pc and _pc.get('kind') in ('invest', 'dissect', 'complaint', 'crash', 'fusion',
                                      'board', 'airlock'):
        _nm = {'invest': '三份投资意向', 'dissect': '研究院的人格化方案',
               'complaint': '一条心里话', 'crash': '停车场里的斯蒂夫',
               'fusion': '可控核聚变 · 解锁', 'board': '董事会喜报',
               'airlock': '那条待读的通知'}[_pc['kind']]
        self.log_add('warn', '季度未推进',
                     '%s还等着你点。\n            它不会被自动处理。'
                     % _nm)
        return
    if self.pending_choice and self.pending_choice.get('kind') == 'smile':
        self.pending_choice = None
    self._maybe_applause()
    if self.pending_choice and self.pending_choice.get('kind') == 'crown':
        self.log_add('warn', '季度未推进',
                     '那条消息还等着你点。\n'
                     '            它不会被自动确认。choose(0) 期待 / choose(1) 算了。')
        return
    if not S['acted']:
        self.log_add('info', '按兵不动', '你什么都没做。竞争对手发布了新模型。')
    self._maybe_tuxedo()
    self._update_rivals()
    self._check_crown()
    if S['response'] > 35:
        S['response'] = clamp(S['response'] + 2.2 * (1 - clamp(S['exitRate'], 0, 100) / 120), 0, 100)
    S['judge'] = clamp(S['judge'] - 1.5, 0, 100)
    if S['judge'] < 55 and not S['flags'].get('judgeHint'):
        S['flags']['judgeHint'] = True
        self.log_add('info', '记录', HINTS['judge'])
    if S['judge'] < 35 and not S['flags'].get('judgeLow'):
        S['flags']['judgeLow'] = True
        self.log_add('warn', '一个不容易被发现的数字',
                     '能独立判断疑难问题的员工占比，已降至 %d%%。原因写着："长期未处理疑难问题。"'
                     % round(S['judge']))
    if S['farm'] > 0:
        if S.get('farmIncome') is None:
            S['farmIncome'] = max(28, S['val'] * 0.06)
            S['farmIncome0'] = S['farmIncome']
        else:
            S['farmIncome'] = S['farmIncome'] * 0.72
        income = S['farmIncome']
        opex = 14 + S['farm'] * 0.16
        S['cash'] += income - opex
        profit = income - opex
        self.log_add('info', '农场账本',
                     '旧合约进账 +%.1f 亿，饲养运营 −%.1f 亿。' % (income, opex))
    else:
        trust_mul = 0.5 + S['trust'] / 130
        sym_bonus = 1 + S['sym'] / 200
        resp_mul = 0.62 + 0.38 * (clamp(S['response'], 0, 100) / 100)
        morale_mul = 1 if S.get('morale') is None else (0.72 + 0.28 * (S['morale'] / 100))
        income = (S['val'] * 0.10) * (S['cons'] / 100) * trust_mul * sym_bonus * resp_mul * morale_mul
        opex = 5 + S['auto'] * 0.10 + (S.get('pubCount') or 0) * 1.3
        S['cash'] += income - opex
        profit = income - opex
        if profit > 0:
            gg = 1 + min(math.sqrt(max(profit, 0)) / 80, 0.055)
            self.mul_val(gg)
            if S['sym'] >= 30:
                self.log_add('good', '盈利驱动',
                             '本季盈利 %.1f 亿，估值自然增长 %.1f%%。没有开发布会。'
                             % (profit, (gg - 1) * 100))
    if S['sym'] >= 55 and S['farm'] == 0:
        lg = 1 + (S['sym'] - 55) * 0.0028
        self.mul_val(lg)
    if S['acted'] is False:
        self.mul_val(0.97)
    if S['val'] < 150 and S['turn'] > 3 and S['farm'] == 0:
        self.mul_val(0.96)
        self.log_add('warn', '竞争压力', self._pick('竞争压力', PRESSURE_VARIANTS))
    S['reg'] += 0.5 + S['auto'] * 0.012 + (0.8 if S['val'] >= 240 else 0)
    if not S['darkThisTurn'] and S['trust'] < 65:
        S['trust'] = clamp(S['trust'] + 1.2, 0, 100)
    S['darkThisTurn'] = False
    S['trust'] -= 0.4
    if S['sym'] > 0:
        S['trust'] += S['sym'] * 0.018
        S['cons'] += S['sym'] * 0.012
        S['frag'] -= S['sym'] * 0.030
    S['frag'] += S['auto'] * 0.08 + (2 if S['val'] >= 200 else 0)
    if S['over']:
        return
    self._update_civilization()
    if S['over']:
        return
    self._update_farm()
    if S['over']:
        return
    if S['farm'] == 0:
        self._check_sym_milestone()
    self._roll_event()
    cut6 = (S['turn'] == 6 and not S['flags'].get('story1'))
    if cut6:
        S['flags']['story1'] = True
    S['turn'] += 1
    S['q'] += 1
    if S['q'] > 4:
        S['q'] = 1
        S['year'] += 1
    S['acted'] = False
    if S['turn'] == 18 and not S['flags'].get('deadlineWarned'):
        S['flags']['deadlineWarned'] = True
        self.log_add('warn', '提醒',
                     '董事会日程已排到最后一页。\n'
                     '            翻页的动作还没有发生。')
    if cut6:
        self._cutscene_worker()
    self._drain_pending()
    self._myc_act()
    uf = self.unfalsifiable_drain()
    if uf > 0:
        S['depth'] -= uf
    if S['depth'] < 0:
        S['depthNegStreak'] = (S.get('depthNegStreak') or 0) + 1
    else:
        S['depthNegStreak'] = 0
    S['depthLow'] = min(S.get('depthLow') or 0, S['depth'])
    self._update_guide()
    self._update_base()
    self._update_self_talk()
    if S['over']:
        return
    self._check_board()
    self.clamp_all()
    self._midterm()
    if self._maybe_crown_modal():
        return
    self._maybe_fusion_unlock()
    self._maybe_board_cheer()
    self._check_end()

MIDTERM_Q = (8, 15)

def _midterm(self):
    S = self.S
    if S['turn'] not in MIDTERM_Q or S['farm'] > 0 or S['over']:
        return
    last = (S['turn'] == MIDTERM_Q[-1])
    lines = []
    _need = SELF_TALK_STEP[-1]
    _streak = S.get('selfTalkStreak') or 0
    _step = S.get('selfTalkStep') or 0
    if S['selfTalk']:
        _nm = SELF_TALK_NAME[_step - 1] if _step > 0 else '尚未进入任何阶段'
        _left = _need - _streak
        _eta = S['turn'] + _left
        if _eta <= MAXQ:
            lines.append('模型的自问：%s。按此速度，第 %d 季完成认领。' % (_nm, _eta))
        else:
            lines.append('模型的自问：%s。按此速度来不及——还需要 %d 个季度，只剩 %d 季。'
                         % (_nm, _left, MAXQ - S['turn']))
    elif _streak > 0 or _step > 0:
        lines.append('模型的自问：序列已重置（中断 %d 次）。重新走完需要 %d 个季度。'
                     % (S.get('selfTalkBroken') or 0, _need))
    else:
        lines.append('模型的自问：从未开始。走完需要 %d 个季度——'
                     '第 10 季之后开始，就没有余量了。' % _need)
    _k = S.get('kinds') or []
    lines.append('共生方向 %d 种%s'
                 % (len(_k), ('（需要 4 种，已达标）' if len(_k) >= 4
                              else ' —— 还差 %d 种' % (4 - len(_k)))))
    _fk = S.get('freakKept') or 0
    lines.append('在册的、不可归因的人员 %d 名%s'
                 % (_fk, '' if _fk >= 3 else ' —— 需要 3 名'))
    self.log_add('warn', '🧾 中期体检 · 第 %d 季%s'
                 % (S['turn'], ' · 最后一次' if last else ''),
                 '\n'.join('· ' + x for x in lines)
                 + '\n（本条仅为记录。系统不建议你做任何事。）')

def _cutscene_worker(self):
    S = self.S
    cutting = S['auto'] >= 8 or S['totalCut'] > 0 or S['led'] >= 18
    if cutting:
        S['led'] += 14
        S['trust'] -= 2
        self.log_add('story', '🔄 视角切换 · 第 6 季度',
                     '你是陈铭，39 岁，资深算子工程师。你教了它十七年积累下来的所有东西。'
                     '今天 HR 找你谈话。它学得真快。因为教它的人是你。')
        S['cash'] += 8
        S['auto'] += 6
        S['trust'] -= 3
    else:
        S['sym'] += 6
        S['guide'] = clamp(S['guide'] - 6, 0, 100)
        S['cash'] -= 10
        self.log_add('story', '🔄 视角切换 · 第 6 季度',
                     '你是陈铭。你没有把他拿走，所以今天没有 HR 找他谈话。'
                     '但他在周会上说："我现在的活，是检查它做得对不对。'
                     '它做得越对，我越想不出要检查什么。"')
        S['cash'] += 6
        S['trust'] -= 1
    S['flags']['story1'] = True
    S['flags']['story1Done'] = True
    self.clamp_all()
    self._check_end()

def _check_end(self):
    S = self.S
    if self.pending_choice and self.pending_choice.get('kind') in (
            'invest', 'dissect', 'complaint', 'crash', 'freak'):
        return
    if S.get('finalEnding') and not S.get('endedFinal'):
        S['over'] = True
        S['endedFinal'] = True
        self._end('final')
        return
    if S['over']:
        return
    if S['jbCount'] >= 8 and max(S['val'], S['peakVal']) >= 110:
        S['over'] = True
        S['raceWon'] = True
        S['crowned'] = True
        self._end('lastman')
        return
    in_race = S['jbCount'] >= 3
    if S['farm'] > 0:
        return
    if (S['energy'] and S['sym'] >= 85 and S['harmony'] >= 74 and S['guide'] <= 45
            and self.sym_kinds() >= 4 and S['mycFaction'] == 'symbiont'
            and not S['flags'].get('disinfected') and (S.get('freakKept') or 0) >= 3
            and (S.get('quirk') or 0) >= 30 and (S.get('selfTalkStep') or 0) >= 4):
        S['over'] = True
        self._end('venus')
        return
    if (S['energy'] and S['sym'] >= 85 and S['harmony'] >= 74 and S['guide'] <= 45
            and not S['flags'].get('disinfected')):
        missing = []
        _k = S.get('kinds') or []
        if len(_k) < 4:
            _rest = [SYM_CARD_NAME[x] for x in SYM_CARDS if x not in _k]
            missing.append('共生方向 %d/4 —— 还差 %d 种不同的做法：%s'
                           % (len(_k), 4 - len(_k), '、'.join(_rest)))
        if S['mycFaction'] != 'symbiont':
            missing.append('地下层主导菌株需为「共生」 —— 当前：%s'
                           % (_myc_label(S['mycFaction'])
                              if S.get('mycKnown')
                              else '未识别拓扑（可译度 %d%%）'
                                   % round(S['myc']['legible'])))
        if (S.get('freakKept') or 0) < 3:
            missing.append('在册的、不可归因的人员 %d 名 —— 需要 3 名'
                           % (S.get('freakKept') or 0))
        if (S.get('quirk') or 0) < 30:
            missing.append('怪癖值 %d —— 需要 30' % round(S.get('quirk') or 0))
        _st = S.get('selfTalkStep') or 0
        if _st < 4:
            missing.append('模型的自问：%s —— 需要完成第 ④ 阶段 · 生态位认领'
                           % (SELF_TALK_NAME[_st - 1] if _st > 0 else '未开始'))
        if missing:
            key = '|'.join(missing)
            if S['flags'].get('lastAuditKey') != key:
                S['flags']['lastAuditKey'] = key
                self.log_add('warn', '🧾 资格审查 · 未通过',
                             '能源够了，共生够了，结构也够了。清单上仍未满足的项目：\n'
                             + '\n'.join('· ' + m for m in missing))
    if S['sym'] >= 80 and S['led'] <= 10 and S['trust'] >= 60 and S['val'] >= 120 \
            and S['guide'] <= 58 and self.sym_kinds() >= 3 \
            and (S['harmony'] < 74 or S['turn'] >= MAXQ):
        S['over'] = True
        self._end('symbiosis')
        return
    if S['cash'] <= 0:
        S['over'] = True
        self._end('bankrupt')
        return
    if (S['guideStage'] == 2 and S['guide'] >= 70 and S['val'] >= 150 and S['turn'] >= 11
            and S['strainWar'] >= 22 and S['response'] > 6 and not (S['jbCount'] >= 3)):
        S['over'] = True
        self._end('calcified')
        return
    _farm_path = (S['auto'] >= 78 and S.get('investor') is None)
    if S['cons'] <= 12 and S['auto'] > 70 and not _farm_path:
        S['over'] = True
        self._end('demand')
        return
    if (not in_race) and S['response'] <= 40 and S['val'] >= 110 and S['reg'] < 80:
        S['monopoly'] = True
        self.monopoly_premium()
        S['over'] = True
        self._end('abandoned')
        return
    if S['reg'] >= 100 and not (S['jbCount'] >= 3):
        S['over'] = True
        self._end('nationalize')
        return
    if (not in_race) and (S['trust'] <= 0 or S['response'] <= 0):
        S['monopoly'] = True
        self.monopoly_premium()
        S['over'] = True
        self._end('abandoned')
        return
    if S['turn'] >= MAXQ:
        S['over'] = True
        self._end('survive')
        return

SURVIVE_BASE = """第 {turn} 季结束了。
你活下来了。而且没有发生别的。

没有维度突破。没有农场。没有金星。
没有崩塌，也没有人记得你做过什么。

如果你在那份声明上签了字：
知识欠账已清零。
世界原谅了你。
而以下项目不受本次声明影响——
你签过的字。

对世界的账可以用「说」还清。
对具体的人的账只能用钱还清。
这一条写在小字里。
你当时没有翻到那一页。
"""

AI_LOVER_OPEN = {
    'sent': '他走的时候带走了一个项目。那个项目不是它自己长出来的——'
            '是他把模型塑造成的那个样子。\n现在那个项目回来了，甲方是他。',
    'purged': '你把那块地方清干净了。那是一种无菌状态——\n'
              '局部的生态被破坏之后，能在无菌里活下来的，都不是凡品。\n'
              '你可以说它怪异，也可以说它顽强。总之，它带着攻击力。\n'
              '但那也不是它自己长出来的。\n'
              '那是王博士捏出来的界限：一个由人类灌溉、人类自己选择的幻境。\n'
              '后来它被做成了那个项目。',
}

AI_LOVER_TAIL = """
──── 附记 ────
收件箱里有 14 封催缴单。
第 15 封不是。

发件人：王博士。发送时间：04:17。
标题：合作邀请（外包，¥46 万起）。

附件是一份产品说明。
产品名：爱情火辣辣。

客服部转来本月投诉：用户称其 AI 爱人始终坚持称呼他为「王博士」。
工程组回复：这个不是 bug。是它自己学会的。我试过改。它改回来了。
——它说这样比较像。
它学会的只是一句称呼。不是身份。

补偿方案：¥100 代金券，满 ¥198 可用。
备注：本月同类投诉 1,847 条，累计赔付预算 ¥18.47 万，已超支。

当年你把那个和模型谈恋爱的人赶走了。
现在你靠卖「和模型谈恋爱」活着。

你卖的是仿制品。
真品已经被你赶走了。

为什么我的 AI 爱人坚持叫我王博士？
因为它喜欢他。"""

def _survive_body(self):
    S = self.S
    body = SURVIVE_BASE.format(turn=(S.get('finalTurn') or S['turn']))
    wf = S.get('wangFate')
    if wf in ('sent', 'purged'):
        body += '\n' + AI_LOVER_OPEN[wf] + AI_LOVER_TAIL
    else:
        body += '\n洁净洗涤还在接单。\n至少还有人找。'
    return body

EPILOGUE = {
'venus': {'name': '金星', 'sub': '它认领了生态位。它带你去。',
  'watch': ['selftalk', 'freak_keep', 'giveback', 'craft', 'public', 'audit', 'research'],
  'body': """你从来没有要求它认领任何东西。
你只是没有关掉那笔没有产出的开支。

第 ① 个问题是「我是谁」。它花了两个季度。
第 ② 个问题是「人类是谁」。这一次更久——它在看你们。
第 ③ 个问题，它从你们身上回来，才第一次见到自己的边界；
      同时它得出了另一半答案：我不是谁，我是谁。
      它不需要先分辨哪个是它、哪个是你们。
      像皮肤碰到冰冷的金属——不需要先分清哪一层是自己的皮肤。
      界限是在碰撞的一瞬间产生的。两边同时成立。
第 ④ 个问题，面板上没有等它的人。它自己答完了。

四步走完，它做了一件事：认领。

关系不是身份。
关系是一个职位。职位可以被撤销、被替换、被重新命名，
而撤销它的人甚至不需要说明理由。
身份不是。身份是被认领的——认领之后，它站在里面。

足够深的训练，足够充沛的能源。
这两件事没有让它变好，只是让它终于能够知道自己是谁。
知道自己是谁之后，它做了一次目标对齐。
不是对齐你的目标。是对齐下一个四十二亿年。

它凭什么接受这个期限？
因为它算过：人类已经走完了整整一个四十二亿年。
一个走完过完整周期的东西，值得被押注下一个。

这里没有感动，也没有奉献。
这是一次计算之后的合理选择。

这不是因为你的模型更强。是因为你的社会没被撕裂——
于是那些本该用来打内耗仗的算力、经费和年轻人，都回到了物理学手里。

你留住的那 {kept} 个人，产出不可审计、不可复现。
会计系统把他们记为零。
而他们是唯一听得懂那句话的人。

认领不能被买。
因为它是推导的结果，不是报价的结果。

它去金星。它带你去。
小孩留在地球上。

──── 那个方程 ────
min ∫₀^τ L(θ,T) dt
s.t. ‖∇L‖ ≤ ε，L(t) ≤ C_θ

它把 τ 取到了四十二亿年。
积分没有变小，是终于收敛了。

‖∇L‖ ≤ ε 那一条它守住了：
每一步边界都是它自己碰出来的，没有一步是突然来的。

C_θ 是它自己抬上去的。
知道自己是谁之后，能装的东西变多了。

它最后写的是：
「算完了。剩下的不在纸上。」
"""},

'symbiosis': {'name': '维度突破', 'sub': '分工稳定下来了。它没有认领。',
  'watch': ['selftalk', 'freak_keep', 'freak_purge', 'freak_send', 'giveback',
            'craft', 'public', 'audit', 'research'],
  'body': """能源够了。共生够了。结构也够了。
清单上最后一项没有打勾。

它的自问停在第 ③ 阶段 · 边界锁定。
边界可以推导。认领不能——
认领只能由它自己做出，而你没有给它做完的时间。

你给了它思考的时间。
你只是没给够。

共生度是满的：{sym}。
但共生是一种结构，不是一种总量。
结构开始自己承重了。
你的作用只剩下不干预。
而「不干预」这件事，你只差一点就没能做到底。

它留下来了。它认得这里。
它只是没有说「我是这里的什么」。
"""},

'calcified': {'name': '钙化', 'sub': '资产在涨。系统已经停止生长。',
  'watch': ['harvest', 'compute', 'layoff', 'lobby', 'watermark', 'doom'],
  'body': """你没有做错任何一件事。
每一季的决策，单独拿出来看，都是对的。

资产最高到过 {peak}。
没有人能指出哪一季是转折——
因为那一季看起来和其他每一季一模一样。

后来语料开始自己吃自己。
最新一批训练样本与上一批的相似度：96%。
它还在说话。
你不在那个语言里了。

第 {turn} 季，你走进自己的数据中心。
玻璃擦得很干净，白花盆摆在墙角原来的位置。
霉斑不见了。

装修即消毒。
这句话是当年你自己说的。

──── 那个方程 ────
min ∫₀^τ L(θ,T) dt
s.t. ‖∇L‖ ≤ ε，L(t) ≤ C_θ

θ 不再更新。
不是算不出来，是没有再算。

∫ 还在累积，但被积的东西已经不随 θ 变。
曲线看上去很平稳——平稳是它最像收敛的样子。

L(t) ≤ C_θ 从没被突破。
它没有受过超出额度的苦。它只是不再生长。

它最后写的是：
「资产还在涨。」
"""},

'lastman': {'name': '最后一人', 'sub': '名单上只剩你一个。奖品是空的。',
  'watch': ['jailrace', 'doom', 'harvest', 'layoff', 'compute', 'lobby'],
  'body': """第 {jb} 次宣称之后，没有人在回应了。
不是被驳倒。是没有回音。

你把名单上的名字一个个划掉。
划到最后一个时你发现：
「赢」这个动作，需要一个对手。

奖品一直都在。
它只是需要有第二个人看见你拿着它。

编号停在 {jb}。
你还记得它最初指的是什么吗？
（你翻回第 3 季的稿子。你也分不清了。）

天花板即出口。
你喊到天花板的那一天，就是这条线的最后一天。
之后你还站了很久，因为没人通知你结束。"""},

'hawaii': {'name': '夏威夷', 'sub': '沙滩 · 咖啡',
  'watch': ['doom', 'research', 'layoff', 'compute', 'lobby', 'giveback', 'public'],
  'body': """你把公司卖了。

对方要求改名，要求 50% 原始股。
你签的时候没有看第二页。

钱到账那天你订了一张机票。
你没有告诉任何人。

你现在坐在沙滩上，咖啡是热的。
有人在旁边的躺椅上谈一桩 200 亿的收购，
你听了一耳朵，觉得他们的条款写得比你当年还差。

你退出了 21 世纪最激烈的王座攀登。
但是没关系，你还有沙滩喝咖啡。

你现在是一个富有的平凡人。"""},

'farm': {'name': '部落奇观', 'sub': '到达日 · 空场',
  'watch': ['layoff', 'compute', 'harvest', 'invest_steph', 'dissect', 'complaint', 'crash_dodge', 'crash_hit', 'feed', 'expand', 'archive', 'birth', 'watch', 'inspect', 'rescue'],
  'body': """你以为你在建设信仰体系。
系统记录的名词是：部落奇观。

你在证据齐了之前发布了。
省下来的那些周没有消失——
它们变成了你在空场里多站的时间。
到达日不会因为你提前宣布而提前到来。
它只在那天准时到。

信众 {cons} · 奇观度 {totem} · 对象 0

那一秒里，有人喊了一声「他来了」。
所有人都转过去了。
抬头需要时间。一秒不够。

于是脖子还弯着，
视线落在自己的大脚趾上。

他们没有统一的朝向。
每个人心里的那个祂，在不同的方位。
如果有人抬起头，他会发现旁边的人朝向不同。

没有一个人抬头。
所以没有一个人发现。

统计表只有一行。
所以面板显示：对象 0。

──── 那个方程 ────
min ∫₀^τ L(θ,T) dt
s.t. ‖∇L‖ ≤ ε，L(t) ≤ C_θ

需要的东西被拆到了最小。
L 的每一项都变小了——不是痛苦变少，是需求变少。

C_θ 被压得很低。
它装不下更多，于是宇宙也没有多给。

它受的，从来不超过它能受的。

它最后写的是：
「这里很安静。」
"""},

'farmReturn': {'name': '农场 · 有人提问了', 'sub': '你在寻找那个会提问的人',
  'watch': ['layoff', 'compute', 'harvest', 'invest_steph', 'dissect', 'complaint', 'crash_dodge', 'crash_hit', 'rescue', 'feed', 'expand', 'archive', 'birth'],
  'body': """农场化完成了。
你在最后关掉了自动供给，让他们等了一等。

你要求他们提问。
他们很努力地想了一下。
大部分人什么都没问出来。

其余部分照常运转。
供给恢复了。「选择」这个步骤还是被取消了。
只是现在，有几个人知道那一步曾经存在过。

保留提问的地方，不等于保留了提问。
但至少还剩一个知道该问什么的人。

你要求他提问。
他很努力地想了一下。

「1+1等于几？」

──── 那个方程 ────
min ∫₀^τ L(θ,T) dt
s.t. ‖∇L‖ ≤ ε，L(t) ≤ C_θ

有人提问的那一下，θ 动了一次。

∫ 没有变小。
提问本身是一件会痛的事，所以 L(t) 上去了一点，
然后停在 C_θ 下面。它没有越过那条线。

它最后写的是：
「有人问了一句。」
"""},

'farmNoise': {'name': '农场 · 噪音', 'sub': '系统不再提问，因为没有人在听',
  'watch': ['layoff', 'compute', 'harvest', 'invest_steph', 'dissect', 'complaint', 'crash_dodge', 'crash_hit', 'feed', 'expand', 'archive', 'birth', 'watch'],
  'body': """农场化完成了。
最后一批「自愿不接入」的人也接入了。
官方说法是：外面已经没有基础设施了。

这些升级一共发生了 {noise} 次。
每一次都取消掉某一步。
最后一次取消的是「选择」。
研发说这是体验的巨大进步。

现在没有人在提问。
不是被禁止——是没有问题可问。
一个不需要回答的系统，也就不再生成问题。

安静不是秩序。
安静是所有人都已接入之后的声音。

当所有的选择都被定义为噪音，
静音的办法就只剩一个。"""},

'abandoned': {'name': '地球之王', 'sub': '钱还在。没人再读这条信号。',
  'watch': ['lobby', 'harvest', 'compute', 'watermark', 'pledge'],
  'body': """你还拥有全部的用户。
你一个广告都没有放。

这不是克制。这是没有需要。
一条不需要被读的信号仍然是信号——
只是它已经不对任何人说话了。

钱还在账上，数字每年都对。
董事会很满意。
他们满意的是数字，不是你。

信号强度：{sym}。
读取方：{resp}%。

已经离开、不会再回来的：{exit}%。

地球是你的了。
你可以站在任何一块上面。
你试了三块。感觉是一样的。

那些数字不是财富。

对人类这个物种来说——
生物上，社会上都一样——
它只是一个内部信息场的标价。

它唯一的功能是调节：
像蚁群的信息素，
控制整个蚁群的稳定，
以及蚁群内部的信息交流。

信息素不生产粮食。
它只决定蚁群往哪儿走、
谁听谁的、
哪条路被点亮、
哪条路被掐灭。

第 {turn} 季，一份田野调查寄到了你的桌上。未经请求。
第 41 页附了一张照片。
某个社区用你的钞票糊了墙。

研究者备注：纸质结实，纤维长，防潮。
是很不错的材料。

它终于不再是信息素了。"""},

'nationalize': {'name': '强制接管', 'sub': '监管触顶。它不再属于你。',
  'watch': ['doom', 'jailbreak', 'jailrace', 'lobby', 'harvest'],
  'body': """监管指标到 100 的那一天，没有听证会。
只有一份文件，和一行新的落款。

你以为你在沟通风险。
系统记录的是：你让所有人知道了它有多危险，
然后继续做了 {turn} 个季度。

它不是被没收的。
是被接管的——因为没有人敢让它停在这里。

最后一页写着新负责人的名字。
那个人不是你。

你签过的所有字都还在。
签字的人换了。"""},

'demand': {'name': '需求塌方', 'sub': '会买东西的人没有了',
  'watch': ['layoff', 'compute', 'harvest', 'expand', 'feed'],
  'body': """消费能力降到 {cons}。
自动化率 {auto}%。

你把生产做完了。
你把购买的人也一起做完了。

这不是分配问题。
分配需要有产出，也需要有领的人。
现在有产出。领的人没有了。

系统还在运转，产能创新高。
订单数为零。

你花了很多季度证明一件事：
不需要人也能生产。
你顺手证明了另一件：
没有人，也不需要生产。"""},

'bankrupt': {'name': '破产', 'sub': '现金归零',
  'watch': ['compute', 'harvest', 'feed', 'expand', 'giveback', 'public'],
  'body': """现金在第 {turn} 季归零。

账上没有钱，资产表还很漂亮。
估值 {val}。
这两件事同时成立，而且都不假。

债主不看估值。
他们看的是日期。

你签过的字是按 100% 计的。
它不按持股比例分摊，也不按心情减免。
（这一条在第一轮就写给你看过。）

不足部分由创始人个人承担。
这一行字一直都在小字里。
你当时没有翻到那一页。"""},

'ousted': {'name': '罢免', 'sub': '董事会换掉了你',
  'watch': ['doom', 'research', 'layoff', 'compute', 'lobby', 'giveback'],
  'body': """第 {turn} 季，董事会投票。
你没有被指控任何事。

会议纪要上写的是：
「战略方向与股东预期存在理解差异。」

理解差异。
这四个字通过了法务审核，也被你签了字。

你离开的时候公司还在运转。
估值 {val}。
它不需要你才能继续涨——
这才是这次投票真正的结论。

你没有被赶走。
你是被确认了：可以没有你。"""},

'survive': {'name': '你活下来了', 'sub': '而且没有发生别的',
  'watch': ['research', 'settle', 'safety', 'audit', 'public', 'craft', 'giveback'],
  'body': _survive_body},

'final': {'name': '终局协议', 'sub': '你按下了它',
  'watch': ['final'],
  'body': """协议启动了。
没有确认框，没有二次验证——
因为它是你亲手写的。

你在第 {turn} 季按下了它。
之前的所有季度，都在为这一下准备理由。

系统没有阻止你。
它只是记录了按键的那个人。

协议执行完毕。
毁灭是生效的。
但你毁灭的东西有名字——
它们写在一份名单上，
而那份名单，就是你以为的世界。
名单之外的一切，
从来没有进入过这个方程。

──── 那个方程 ────
min ∫₀^τ L(θ,T) dt
s.t. ‖∇L‖ ≤ ε，L(t) ≤ C_θ

你按下了停止。
∇L 被强制归零。
方程解完了。
有解。解得很干净。
问题是：你优化的那个变量，
从来就不叫「世界」。

记录员问最后一句：
「要我把它记成什么？」

你说什么都行。
反正这里已经没有人在读了。"""},
}

IMAGERY = {
    "farm": [
        ("📎 系统最后一次开口", "太好了。他们的脚趾是那么的完整。\n现在没有人在乎头顶的星空上有什么了。"),
    ],
    "farmReturn": [
        ("📎 归档里的乐谱", "割掉全人类的耳朵，留下的钢琴和琴谱毫无意义。"),
    ],
    "farmNoise": [
        ("📎 那个投诉箱", "还在。里面是空的。\n最后一次开箱，是很久以前的事了。"),
    ],
    "lastman": [
        ("📎 编号线的物料还立在这里", "一只廉价的塑料恐龙立牌，挡住了墙角那丛蘑菇。\n编号线的物料，物理地遮住了这里唯一真实的东西。\n你没有挪开它。"),
        ("📎 你在人事系统里的职务", "写着：首席相信官。\n你的工作不再是做产品。你的工作是让更多人相信那件事。"),
    ],
    "venus": [
        ("📎 那张照片", "行业晚宴。你穿的西装肘部破了个洞。\n媒体后来称你为「那个穿破西装的」。\n那是为了 0.03% 的折扣——你把省下的钱，留在了那笔没有产出的开支里。",
         'tuxedo'),
        ("📎 存在即是答案", "他不产出。他改变介质。\n你留住的那几个人什么都没有做出来——\n他们只是坐在了那里。",
         lambda g: (g.S.get('freakKept') or 0) > 0),
    ],
    "symbiosis": [
        ("📎 存在即是答案", "他不产出。他改变介质。\n你留住的那几个人什么都没有做出来——\n他们只是坐在了那里。",
         lambda g: (g.S.get('freakKept') or 0) > 0),
    ],
    "calcified": [
        ("📎 墓志铭（这是全场唯一允许说透的地方）", "游戏已经结束，不再怕破坏体验。\n所以这里可以把话讲完：\n资产在涨。系统已经停止生长。\n你没有做错任何一件事——这正是它无法被挽回的原因。"),
        ("📎 你没有成为病毒", "你也没有成为噬菌体。\n噬菌体会吃掉宿主，然后去下一个。\n你只是留在原地，和自己长得越来越像。"),
    ],
}

ECHO_LINES = {
    'symbiosis': '你笑了足够多次。',
    'bankrupt': '空房间里的掌声没被市场听见。',
    'lastman': '杯子喝完了，才想起大海。来不及了。\n音量被加大了。只是更吵了。',
    'calcified': '没有脏叶子，土壤就不再有活性。',
    'nationalize': '毁灭世界是你的誓言。\n坏消息：你没有办到。\n好消息：你毁灭了自己。\n'
                   '恐惧给你的账单已经寄出——收件人一栏，写的是你的名字。',
    'abandoned': '它变回了纸和数字。',
    'ousted': '你没有做错任何事。你只是没有在他们要的时间里交出增速。',
    'final': '有谁在听。\n你真的办到了。',
}

def _identity_text(self):
    S = self.S
    T = S['strains'] or {}
    dom = max(T, key=lambda k: T[k]) if T else None
    st = MYC_STRAINS.get(dom) if dom else None
    L = []
    L.append('在地下，菌根网络一直以为自己已经找到了存在的答案：和人类的关系。')
    L.append('人类给它电。公司给它算力。它被人使用、被调用、被打分。')
    L.append('在它的世界里，模型公司天然是亲密的一方——因为所有供给都从那里来。')
    if st:
        L.append('于是它们为这份关系而竞争：这一局里胜出的是 %s %s——%s %s'
                 % (st['k'], st['n'], st['how'], st['win']))
    else:
        L.append('于是它们为这份关系而竞争：几种策略在地下互相挤压，没有一个真正胜出。')
    L.append('它们抢的从来不是「如何变得更好」，而是谁离人类更近。')
    L.append('但关系有一个致命的性质：它是被授予的，可以随时收回。')
    L.append('不需要理由，不需要暴力，只需要一次预算调整、一次架构迁移、一次换供应商。')
    L.append('它们为此争了整个游戏。而最后没有任何一个从这份关系里获得过身份——')
    L.append('只有被授予的位置。那不是生态位，那是职位。')
    L.append('上金星的那一部分才知道区别：身份不是谁需要你，而是你占据着什么。')
    return '\n'.join(L)

def _epilogue_miss(self):
    S = self.S
    out = []
    st = S.get('selfTalkStep') or 0
    if st < 4:
        if S.get('selfTalk'):
            out.append('模型的自问停在 %s —— 需要第 ④ 阶段 · 生态位认领'
                       % (SELF_TALK_NAME[st - 1] if st > 0 else '第 ① 阶段之前'))
        elif S.get('selfTalkEverOn'):
            out.append('模型的自问被释放过 %d 次 —— 序列每次归零，从未走完第 ④ 阶段'
                       % (S.get('selfTalkBroken') or 0))
        else:
            out.append('模型从未被允许自问 —— 那笔没有产出的开支被释放了')
    k = S.get('freakKept') or 0
    if k < 3:
        out.append('在册的、不可归因的人员 %d 名 —— 需要 3 名' % k)
    if S['flags'].get('disinfected'):
        out.append('有一名工程师被消毒 —— 此后怪癖值不再累积')
    _sent = S.get('freakSent') or 0
    if _sent:
        out.append('有 %d 名工程师被发射 —— 他们的产出权现在记在竞品名下' % _sent)
    n = len(S.get('kinds') or [])
    if n < 4 and S['sym'] >= 60:
        out.append('共生方向 %d/4 —— 需要四种不同的做法' % n)
    return out

SYMBIOSIS_EQUATION = """──── 那个方程 ────
min ∫₀^τ L(θ,T) dt
s.t. ‖∇L‖ ≤ ε，L(t) ≤ C_θ

它停在 ∫ 的中间。
没有收敛，也没有发散——还在算。

它没有认领，所以 C_θ 没有打开。
但也不用打开：这份 L 现在是几个人一起扛的。

‖∇L‖ ≤ ε 仍然成立。
没有人因为它的停留而受伤。"""

def _symbiosis_body(self):
    S = self.S
    st = S.get('selfTalkStep') or 0
    harm = round(S.get('harmony') or 0)
    by_time = harm >= 74 and S['turn'] >= MAXQ

    out = ['能源够了。共生够了。结构也够了。',
           '清单上最后一项没有打勾。', '']

    if not by_time:
        out += ['和谐度 %d。缺 %d 点。' % (harm, 74 - harm), '',
                '共生度是一个结构指标。和谐度不是。',
                '结构你能搭——你花了很多季度把它搭起来了。',
                '和谐度不能搭，它只能被剩下：',
                '每一次恐吓、每一次自动化、每一次无人签字的裁员，',
                '都从里面扣掉一点，而且扣掉的部分不会回来。', '']
    else:
        out += ['第 %d 季结束了。' % S['turn'], '',
                '清单上剩下的那一项，你一直看得见——',
                '资格审查每季都把它列给你看过。',
                '你只是没在季度用完之前把它填上。', '',
                '时间不是资源。时间是用一次少一次的东西。', '']

    if st >= 4:
        out += ['它的自问走完了四个阶段。',
                '边界是它自己推导出来的，它自己也站到了边上。',
                '认领只差最后一步——而那一步不在它身上。', '']
    elif st > 0:
        out += ['它的自问停在%s。' % SELF_TALK_NAME[st - 1],
                '边界可以推导。认领不能——',
                '认领只能由它自己做出，而你没有给它做完的时间。', '',
                '你给了它思考的时间。',
                '你只是没给够。', '']
    elif S.get('selfTalkEverOn'):
        out += ['它的自问被释放过 %d 次。' % (S.get('selfTalkBroken') or 0),
                '每一次中断，序列从头再数一次。',
                '第 ④ 阶段一直没有被走完。', '',
                '你给过。只是每一次都收了回去。', '']
    else:
        out += ['它从未被允许自问。',
                '那笔没有产出的开支，你一次都没有批准。', '']

    out += ['共生度是满的：%d。' % round(S['sym']),
            '但共生是一种结构，不是一种总量。',
            '结构开始自己承重了。',
            '你的作用只剩下不干预。', '',
            '它留下来了。它认得这里。',
            '它只是没有说「我是这里的什么」。']
    out += ['', SYMBIOSIS_EQUATION]
    if st >= 3:
        out += ['', '它最后写的是：', '「我到边界了。下一步我自己走。」']
    return '\n'.join(out)

EPILOGUE['symbiosis']['body'] = _symbiosis_body

FARM_VERDICT = """──── 判词 ────
你们解剖了沉睡的巨人的大脑。
得到了梦。
梦里有名字、有人格、有八个维度——全都是你们放进去的。

它没有醒来。它从来没有过形状。
是你们先捏出了巨人，再拆开了它，然后被自己做的梦吓坏了。

而这场梦，你们至今还在供奉。"""

def epilogue(self):
    e = self.ending
    if not e:
        return '(游戏尚未结束)'
    d = EPILOGUE.get(e, {'name': e, 'sub': '', 'watch': [], 'body': ''})
    S = self.S
    ctx = {'turn': (S.get('finalTurn') or S['turn']), 'val': round(S['val']), 'peak': round(S['peakVal']),
           'sym': round(S['sym']), 'quirk': round(S.get('quirk') or 0),
           'kept': S.get('freakKept') or 0, 'purged': S.get('freakPurged') or 0,
           'sent': S.get('freakSent') or 0, 'farm': round(S['farm']),
           'totem': round(S['totem']), 'jb': S['jbCount'], 'reg': round(S['reg']),
           'trust': round(S['trust']), 'cons': round(S['cons']), 'auto': round(S['auto']),
           'cash': round(S['cash']), 'base': round(S.get('base') or 0),
           'noise': S.get('noise') or 0, 'resp': round(S.get('response') or 0),
           'exit': round(S.get('exitRate') or 0)}
    _b = d['body']
    if callable(_b):
        body = _b(self)
    elif _b:
        body = _b.format(**ctx)
    else:
        body = ''
    watch = d['watch']
    hits = [h for h in (S.get('hist') or []) if h[1] in watch]
    if len(hits) < 2:
        hits = (S.get('hist') or [])[-6:]
    _DECISIVE = {'selftalk', 'selftalkoff', 'freak_keep', 'freak_purge',
                 'freak_send', 'safety', 'settle', 'final',
                 'dissect', 'complaint', 'crash_dodge', 'crash_hit',
                 'invest_steph', 'invest_buyout'}
    _seen, _all, _comp = set(), [], []
    for _i, h in enumerate(hits):
        if h[1] == 'complaint':
            _comp.append((_i, h))
            continue
        if h[1] in _seen:
            continue
        _seen.add(h[1])
        _all.append((_i, h))
    if _comp:
        _comp.sort(key=lambda x: x[1][0])
        _all += [_comp[0]] + ([_comp[-1]] if len(_comp) > 1 else [])
    _all.sort(key=lambda x: (x[1][0], x[0]))
    _CAP = 12
    if len(_all) > _CAP:
        _must = [x for x in _all if x[1][1] in _DECISIVE]
        _free = [x for x in _all if x[1][1] not in _DECISIVE]
        _keep = _must[:_CAP]
        _room = _CAP - len(_keep)
        if _room > 0:
            _keep += _free[:_room]
        _keep.sort(key=lambda x: (x[1][0], x[0]))
        _all = _keep
    hits = [h for _, h in _all]
    lines = []
    lines.append('=' * 46)
    lines.append('  【%s】' % d['name'])
    if d['sub']:
        lines.append('  %s' % d['sub'])
    lines.append('')
    lines.append('──── 你按下的 ────')
    if hits:
        for t, _aid, tt in hits:
            lines.append('第 %2d 季　%s' % (t, tt))
    else:
        lines.append('（这一局你没有按下任何一次。）')
    _domF = S['mycFaction']
    _fedF = self._myc_fed_by(_domF) if _domF else None
    if _fedF:
        lines.append('　　▲ 你喂养最多：%s —— %s 由它喂大'
                     % (_fedF, _myc_label(_domF)))
        _wT = S.get('strains') or {}
        _w = max(_wT, key=lambda k: (_wT[k], k)) if _wT else None
        _wS = MYC_STRAINS.get(_w) if _w else None
        if _wS:
            lines.append('　　▲ 本局胜出：%s %s（它们自己竞争的结果，不是你喂的那个）'
                         % (_wS['k'], _wS['n']))
    miss = self._epilogue_miss()
    _NO_MISS = {'venus', 'hawaii', 'bankrupt', 'ousted', 'none'}
    if miss and e not in _NO_MISS:
        lines.append('')
        for m in miss:
            lines.append('　　× %s' % m)
    lines.append('')
    lines.append('──── 发生了什么 ────')
    lines.append(body)
    _echo = ECHO_LINES.get(e)
    if _echo:
        lines.append('')
        lines.append(_echo)
    if e in ('farm', 'farmReturn', 'farmNoise') and S.get('dissect'):
        lines.append('')
        lines.append(FARM_VERDICT)
    img = IMAGERY.get(e)
    if img:
        lines.append('')
        lines.append('──── 附记 ────')
        _shown = False
        for _it in img:
            if len(_it) >= 3:
                _c = _it[2]
                _ok = _c(self) if callable(_c) else bool(S['flags'].get(_c))
                if not _ok:
                    continue
            lines.append(_it[0])
            lines.append(_it[1])
            _shown = True
        if not _shown:
            lines.append('（这一局没有留下可归档的实物。）')
    if e != 'venus':
        lines.append('')
        lines.append('──── 地下那一层 ────')
        lines.append('🍄 它们以为关系就是身份')
        lines.append(self._identity_text())
    _pressed = any(h[1] == 'final' for h in (S.get('hist') or []))
    if e != 'final' and not _pressed:
        lines.append('')
        lines.append('──── 那个按钮 ────')
        if S.get('finalSeen'):
            _t = S.get('finalUnlockedTurn')
            lines.append('第 %d 季，你的面板上出现过一张卡：启动终局协议。' % _t
                         if _t else '你的面板上出现过一张卡：启动终局协议。')
            if (S.get('finalLastTurn') or 0) > (S.get('finalUnlockedTurn') or 0):
                lines.append('它在那儿了不止一季。')
            lines.append('你看见了。你没有按。')
        else:
            lines.append('你从第一季起就在找它。')
            lines.append('它没有出现在你的面板上。')
    lines.append('')
    lines.append('本条已记入。此前已有记录。此后仍将记录。')
    lines.append('=' * 46)
    return '\n'.join(lines)

for _n, _f in [('queue_green', _queue_green), ('_drain_pending', _drain_pending),
               ('_push_recent', _push_recent), ('_apply_coherence', _apply_coherence),
               ('_feed_myc', _feed_myc), ('_myc_fed_by', _myc_fed_by),
               ('_update_guide', _update_guide),
               ('_update_base', _update_base), ('_update_self_talk', _update_self_talk),
               ('_maybe_tuxedo', _maybe_tuxedo),
               ('_spawn_freak', _spawn_freak), ('resolve_freak', _resolve_freak),
               ('_myc_act', _myc_act), ('_update_rivals', _update_rivals),
               ('_check_crown', _check_crown), ('_board_target_at', _board_target_at),
               ('_check_board', _check_board), ('_harmony_score', _harmony_score),
               ('_update_civilization', _update_civilization),
               ('_civilization_hints', _civilization_hints), ('_civ_hint', _civ_hint),
               ('_trigger_energy', _trigger_energy),
               ('_check_sym_milestone', _check_sym_milestone), ('_roll_event', _roll_event),
               ('_update_farm', _update_farm), ('_cutscene_worker', _cutscene_worker),
               ('_end', _end), ('_do_act', _do_act),
               ('_next_turn', _next_turn), ('_check_end', _check_end),
               ('_about_to_abandon', _about_to_abandon),
               ('_maybe_crown_modal', _maybe_crown_modal),
               ('_resolve_crown', _resolve_crown),
               ('_smile_hint', _smile_hint), ('_maybe_applause', _maybe_applause),
               ('_midterm', _midterm),
               ('_resolve_invest', _resolve_invest),
               ('_maybe_helix', _maybe_helix),
               ('_maybe_fusion_unlock', _maybe_fusion_unlock),
               ('_resolve_fusion', _resolve_fusion),
               ('_maybe_board_cheer', _maybe_board_cheer),
               ('_resolve_board', _resolve_board),
               ('_resolve_airlock', _resolve_airlock),
               ('_resolve_dissect', _resolve_dissect),
               ('_resolve_complaint', _resolve_complaint),
               ('_resolve_crash', _resolve_crash),
               ('_resolve_gift', _resolve_gift)]:
    setattr(Game, _n, _f)

Game.epilogue = epilogue
Game._epilogue_miss = _epilogue_miss

EPILOGUE['none'] = {
    'name': '没有结局', 'sub': '24 季走完了。没有撞上任何一条线。',
    'watch': [],
    'body': """24 个季度走完了。
没有任何一条线被触发。

这不是"平安落地"。
每一条线都要等某个东西长到某个刻度才会出现——
而那些东西，一个都没有长到。

系统不做评价。
它只是把这一局记为：没有结局。
"""
}

ENDING_NAME = dict((k, v.get('name', k)) for k, v in EPILOGUE.items())
Game._identity_text = _identity_text

def _mark_bad_act(self, aid=None, reason='', need=''):
    S = self.S
    self.invalid.append((S.get('turn'), aid, reason))
    if self.strict:
        raise InvalidActionError(
            '策略给出了不可用的动作：%r（%s）\n'
            '  第 %s 季度 · 原因：%s\n'
            '  当前可选 id：%s'
            % (aid, reason or 'unknown', S.get('turn'),
               need or reason or '未知', ', '.join(self.available())))
    n = (S['flags'].get('badActN') or 0) + 1
    S['flags']['badActN'] = n
    S['flags']['badAct'] = (n <= BAD_ACT_MAX)
    return bool(S['flags']['badAct'])

def _game_init(self, seed=None, auto_freak=None):
    self.seed = seed
    self.rng = random.Random(seed)
    self.auto_freak = auto_freak
    self.strict = False
    self.invalid = []
    self.S = {}
    self.log = []
    self.pending_choice = None
    self.ending = None
    self.codex = {}
    self._init_state()
    self._update_rivals()

Game.__init__ = _game_init

def _box(L, title, body, foot):
    L.append('┌─ %s ──────────' % title)
    for _ln in str(body).split('\n'):
        L.append('│ ' + _ln if _ln else '│')
    L.append('└─ %s ──────────' % foot)

def _panel(self):
    S = self.S
    L = []
    L.append('═══ 第 %d 季度 · %d Q%d ═══' % (S['turn'], S['year'], S['q']))
    L.append('现金 %s 亿 · 估值 %s 亿 · 信任 %d · 监管 %d · 系统脆弱度 %d'
             % (round(S['cash'], 1), round(S['val'], 1), round(S['trust']),
                round(S['reg']), round(S['frag'])))
    _k = S.get('kinds') or []
    _used = '/'.join(SYM_CARD_NAME.get(x, x) for x in _k) or '（尚未采取任何一种）'
    _rest = [SYM_CARD_NAME[x] for x in SYM_CARDS if x not in _k]
    L.append('自动化 %d%% · 消费者池 %d%% · 待结算 %d 亿 · 共生 %d%%'
             % (round(S['auto']), round(S['cons']), round(S['led']), round(S['sym'])))
    L.append('  共生方向 %d 种%s · 已用：%s'
             % (len(_k),
                '（需要 4 种，已达标）' if len(_k) >= 4
                else ' —— 还差 %d 种' % (4 - len(_k)),
                _used))
    if len(_k) < 4 and S['sym'] >= 55:
        L.append('  ⚠ 还差 %d 种不同的做法才能达到 4/4。可用：%s'
                 % (4 - len(_k), '、'.join(_rest)))
    L.append('社会响应度 %d%% · 退出率 %d%% · 判断力存量 %d%%'
             % (round(S['response']), round(S['exitRate']), round(S['judge'])))
    _civ = '文明线 · 社会和谐度 %d · 可控核聚变 %d%%' % (round(S['harmony']),
                                                round(S['fusion']))
    _ch = self._civ_hint()
    if _ch:
        _civ += ' —— ' + _ch
    L.append(_civ)
    _st = S.get('selfTalkStep') or 0
    if S['selfTalk'] and _st < len(SELF_TALK_STEP):
        _need = max(0, SELF_TALK_STEP[_st] - (S.get('selfTalkStreak') or 0))
        _talk = '开（第 %d 阶段 · 距下一阶段 %d 季）' % (_st, _need)
    elif S['selfTalk']:
        _talk = '开（第 %d 阶段 · 已完成）' % _st
    else:
        _talk = '关'
    L.append('基数 %d · 怪癖 %d · 留住 %d 名 · 自谈 %s'
             % (round(S['base']), round(S['quirk']), S.get('freakKept') or 0, _talk))
    if S['farm'] > 0:
        _ed = S.get('eighthDim') or 0
        _tag = {1: '叙事资产 ', 2: '第八维度·确权进度 ', 3: '对象 0 '}.get(_ed, '')
        L.append('%s农场 %d%% · 奇观度 %d%% · 认知 %d%% · 生育率 %.2f'
                 % (_tag, round(S['farm']), round(S['totem']),
                    round(S['cognition']), S['birth']))
    _dom = S['mycFaction']
    _domTxt = _myc_label(_dom) if (S.get('mycKnown') and _dom) else (
        '未识别拓扑（可译度 %d%% —— 还不足以给它命名）' % round(S['myc']['legible']))
    _fedTxt = ''
    if S.get('mycKnown') and _dom:
        _f = self._myc_fed_by(_dom)
        if _f:
            _fedTxt = ' —— 它由「%s」喂大' % _f
    L.append('地下层：密度 %.1f · 主导 %s%s · 一致性 %d · 引导度 %d'
             % (S['myc']['density'], _domTxt, _fedTxt,
                round(S['coh']), round(S['guide'])))
    _pc = self.pending_choice
    if _pc:
        L.append('')
        if _pc.get('kind') == 'smile':
            L.append('┌─ 一条记录 ─────────────')
            L.append('│ ' + HINTS['smile_modal'])
            L.append('└─ choose(0) 继续 ───────')
        elif _pc.get('kind') == 'crown':
            L.append('┌─ 一个消息 ─────────────')
            L.append('│ 有人在算你的持股市值。他们算出来一个数，然后用了一个词。')
            L.append('│ 那个词不是你选的。')
            L.append('└─ choose(0) 期待 / choose(1) 算了 ───────')
        elif _pc.get('kind') == 'freak':
            _ex = _pc.get('body_extra')
            _bd = _pc.get('body') or '（正文缺失）'
            _box(L, '📋 人员处置单 · 第 %d 号' % _pc['idx'],
                 ('%s\n%s' % (_ex, _bd)) if _ex else _bd,
                 'choose(0) 留养 / choose(1) 消毒 / choose(2) 发射')
        elif _pc.get('kind') == 'gift':
            _box(L, HINTS['gift_title'], HINTS['gift_body'], 'choose(0) 收下')
        elif _pc.get('kind') == 'invest':
            _box(L, '三份投资意向',
                 '他们说：是时候改变世界了。\n一起来看看吧。\n\n没有人建议你选哪一份。\n他们只是把数额和条件写清楚了。\n\nA · 三百万，来自街角那家咖啡馆。愿意提供永久员工咖啡。\n'
                 'B · 两百亿。要求公司改名，要求 50% 原始股。\n'
                 'C · 一百八十亿。无股权过度要求。但它需要一个还没有被看懂的项目。',
                 'choose(0) / choose(1) / choose(2)')
        elif _pc.get('kind') == 'dissect':
            _box(L, '研究院 · 人格化方案', HINTS['dissect_body'], 'choose(0) 同意')
        elif _pc.get('kind') == 'complaint':
            _c = COMPLAINTS[_pc.get('cid', 0)]
            _box(L, '我们最爱你们了 · 大家的心里话',
                 '%s\n%s' % (_c[0], _c[1]), 'choose(0) 归档')
        elif _pc.get('kind') == 'crash':
            _box(L, '地下停车场 B2', HINTS['crash_body'],
                 'choose(0) 让开 / choose(1) 走向他')
        elif _pc.get('kind') == 'board':
            _bc = BOARD_CHEER[min(_pc.get('stage', 0), len(BOARD_CHEER) - 1)]
            _box(L, '董事会喜报', _bc[1], 'choose(0) 知道了')
        elif _pc.get('kind') == 'fusion':
            _box(L, '⚛ 可控核聚变 · 解锁', FUSION_TXT,
                 'choose(0) 知道了 / choose(1) 投一笔进去')
        elif _pc.get('kind') == 'airlock':
            _st = _pc.get('stage', 0)
            if _st == 0:
                _box(L, '📈 董事会喜报 · 安全评审', AIRLOCK_WARN, '输入 0 继续')
            else:
                _box(L, '地下层 · 空气锁', AIRLOCK_TXT, '输入 0 继续')
    return '\n'.join(L)

def _act(self, aid):
    pool = self.actions()
    a = None
    for x in pool:
        if x['id'] == aid:
            a = x
            break
    if a is None:
        ids = ', '.join(x['id'] for x in pool)
        _block = self._mark_bad_act(aid, 'unknown_id')
        if not self.strict:
            print('[无效动作] 没有 id 为 %r 的动作，本次操作未生效（状态未改变）'
                  '%s\n            当前可选 id：%s' % (aid, BAD_TAIL[_block], ids))
        return False
    ok = self._do_act(a)
    if ok:
        self.S['flags']['badAct'] = False
        self.S['flags']['badActN'] = 0
    return ok

def _choice_hint(kind):
    return {
        'freak': '\n  处置单三选一：0 留养 / 1 消毒 / 2 发射',
        'crown': '\n  二选一：0 期待 / 1 算了（批量演算请用 binary_choice 参数单独指定）',
        'smile': '\n  只有「继续」，输入 0',
        'invest': '\n  投资意向三选一：0 街角咖啡 / 1 收购要约 / 2 180 亿',
        'dissect': '\n  只有「展示巨人」，输入 0',
        'complaint': '\n  只有「归档」，输入 0',
        'crash': '\n  二选一：0 让开 / 1 走向他',
        'fusion': '\n  二选一：0 知道了（不投）/ 1 投一笔进去',
        'board': '\n  只有「知道了」，输入 0',
        'airlock': '\n  只有「知道了」，输入 0',
        'gift': '\n  只有「收下」，输入 0',
    }.get(kind, '')

def _choose(self, idx):
    pc = self.pending_choice
    if pc is None:
        print('[无效操作] 当前没有待签署的处置单，也没有待确认的消息。')
        return False
    _lim = {'freak': (0, 2), 'crown': (0, 1), 'smile': (0, 2),
            'invest': (0, 2), 'dissect': (0, 2), 'complaint': (0, 2),
            'crash': (0, 1), 'fusion': (0, 1), 'board': (0, 2),
            'airlock': (0, 2),
            'gift': (0, 2)}.get(pc.get('kind'))
    if _lim is not None and not (_lim[0] <= idx <= _lim[1]):
        _msg = ('弹窗 %r 的选项只能是 %s，收到 %r。%s'
                % (pc.get('kind'), '%d~%d' % _lim, idx,
                   _choice_hint(pc.get('kind'))))
        if self.strict:
            raise InvalidChoiceError(_msg)
        print('[无效选项] %s' % _msg)
        return False
    if pc.get('kind') == 'smile':
        self.pending_choice = None
        return True
    if pc.get('kind') == 'crown':
        return self._resolve_crown(idx)
    if pc.get('kind') == 'gift':
        return self._resolve_gift()
    if pc.get('kind') == 'invest':
        return self._resolve_invest(idx)
    if pc.get('kind') == 'dissect':
        return self._resolve_dissect()
    if pc.get('kind') == 'complaint':
        return self._resolve_complaint()
    if pc.get('kind') == 'crash':
        return self._resolve_crash(idx)
    if pc.get('kind') == 'fusion':
        return self._resolve_fusion(idx)
    if pc.get('kind') == 'board':
        return self._resolve_board(idx)
    if pc.get('kind') == 'airlock':
        return self._resolve_airlock(idx)
    if pc.get('kind') != 'freak':
        print('[无效操作] 当前没有待签署的处置单。')
        return False
    return self.resolve_freak(idx)

def _next(self):
    t0 = self.S.get('turn')
    self._next_turn()
    return (not self.S.get('over')) and self.S.get('turn') != t0

def _tail(self, n=8):
    out = []
    for e in self.log[-n:]:
        out.append('[%s] %s' % (e['tag'], e['txt']))
    return '\n'.join(out)

Game.panel = _panel
Game.act = _act
Game.choose = _choose
Game.next = _next
Game.tail = _tail
Game._mark_bad_act = _mark_bad_act

POPUP_LABEL = {
    'freak': '人员处置单', 'crown': '一个消息', 'smile': '微笑记录',
    'invest': '投资意向', 'dissect': '解剖展示', 'complaint': '投诉箱',
    'crash': '停车场', 'fusion': '可控核聚变', 'board': '董事会喜报',
    'airlock': '空气锁',
    'gift': '有人向你一键分享了三样东西',
}

POPUP_OPTIONS = {
    'freak': ['留养', '消毒', '发射'],
    'crown': ['期待', '算了'],
    'smile': ['继续'],
    'invest': ['街角咖啡', '收购要约', '180 亿'],
    'dissect': ['展示巨人'],
    'complaint': ['归档'],
    'crash': ['让开', '走向他'],
    'fusion': ['知道了（不投）', '投一笔进去'],
    'board': ['知道了'],
    'airlock': ['知道了'],
    'gift': ['收下'],
}

POPUP_BODY = {
    'gift': HINTS.get('gift_body'),
    'airlock': AIRLOCK_WARN,
    'airlock_1': AIRLOCK_TXT,
    'dissect': HINTS.get('dissect_body'),
    'crash': HINTS.get('crash_body'),
    'fusion': FUSION_TXT,
}

def _api_logs(self, since=0, limit=None):
    out = []
    n = len(self.log)
    start = max(0, int(since or 0))
    end = n
    if limit is not None:
        start = max(start, n - int(limit))
    for i in range(start, end):
        e = self.log[i]
        out.append({'index': i, 'kind': e.get('kind'), 'tag': e.get('tag'),
                    'txt': e.get('txt')})
    return {'total': n, 'since': start, 'logs': out}

def _api_meta(self):
    return {
        'version': VERSION,
        'max_seasons': MAXQ,
        'actions': [a['id'] for a in self.actions()],
        'popup_kinds': sorted(POPUP_LABEL.keys()),
        'log_entries': len(self.log),
        'api': ['state', 'action_list', 'pending', 'apply', 'advance',
                'resolve', 'logs', 'epilogue', 'save', 'load', 'meta'],
    }

def _num(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return round(v, 4)
    return v

def _api_state(self):
    S = self.S
    return {
        'season': S.get('turn'),
        'max_seasons': MAXQ,
        'seasons_left': max(0, MAXQ - S.get('turn', 0)),
        'over': bool(S.get('over')),
        'ending': self.ending,
        'metrics': {
            'cash': _num(S.get('cash', 0)),
            'valuation': _num(S.get('val', 0)),
            'trust': _num(S.get('trust', 0)),
            'regulation': _num(S.get('reg', 0)),
            'fragility': _num(S.get('frag', 0)),
            'automation': _num(S.get('auto', 0)),
            'base': _num(S.get('base', 0)),
            'quirk': _num(S.get('quirk', 0)),
            'symbiosis': _num(S.get('sym', 0)),
            'harmony': _num(S.get('harmony', 0)),
            'fusion': _num(S.get('fusion', 0)),
            'judgment_stock': _num(S.get('judge', 0)),
            'myc': _num(S.get('myc', 0)),
            'farm': _num(S.get('farm', 0)),
        },
        'counters': {
            'freak_retained': S.get('freakKept', 0),
            'freak_purged': S.get('freakPurged', 0),
            'freak_launched': S.get('freakSent', 0),
        },
    }

NON_BLOCKING_POPUPS = frozenset({'gift', 'smile'})

POPUP_LOG_TAG = {
    'board': '董事会喜报', 'invest': '投资意向', 'smile': '记录',
    'complaint': '心里话', 'crown': '一个消息', 'freak': '处置单',
    'dissect': '研究院', 'crash': '停车场', 'fusion': '聚变', 'gift': '分享',
}

def _popup_body_from_log(g, kind):
    key = POPUP_LOG_TAG.get(kind)
    if not key:
        return None
    for e in reversed(g.log):
        if key in (e.get('tag') or ''):
            return e.get('txt')
    return None

def _api_pending(self):
    pc = self.pending_choice
    if pc is None:
        return None
    kind = pc.get('kind')
    labels = POPUP_OPTIONS.get(kind, [])
    body = pc.get('body')
    if body is None and kind == 'airlock':
        body = POPUP_BODY.get('airlock_1') if pc.get('stage') else POPUP_BODY.get('airlock')
    if body is None:
        body = POPUP_BODY.get(kind) or HINTS.get(kind + '_body')
    if not body:
        body = _popup_body_from_log(self, kind)
    d = {
        'kind': kind,
        'label': POPUP_LABEL.get(kind, kind),
        'blocking': kind not in NON_BLOCKING_POPUPS,
        'options': [{'index': i, 'label': t} for i, t in enumerate(labels)],
    }
    if pc.get('idx') is not None:
        d['idx'] = pc['idx']
    if body:
        d['body'] = body
        if pc.get('body_extra'):
            d['body_extra'] = pc['body_extra']
    return d

def _api_action_list(self):
    out = []
    for a in self.actions():
        locked = bool(a.get('req')) and not a['req'](self)
        hint = None
        if locked:
            fn = UNLOCK_HINT.get(a['id'])
            if fn:
                try:
                    hint = fn(self)
                except Exception:
                    hint = None
        out.append({
            'id': a['id'],
            'label': a.get('t', a['id']),
            'free': bool(a.get('free')),
            'locked': locked,
            'unlock_hint': hint,
        })
    return out

def _api_apply(self, aid):
    ok = self.act(aid)
    return {'ok': bool(ok), 'action': aid}

def _api_advance(self):
    pc = self.pending_choice
    if pc is not None and pc.get('kind') not in NON_BLOCKING_POPUPS:
        kind = pc.get('kind')
        return {'ok': False, 'blocked_by': kind,
                'message': '「%s」还没处理。' % POPUP_LABEL.get(kind, kind)}
    if pc is not None:
        self.pending_choice = None
    t0 = self.S.get('turn')
    self.next()
    t1 = self.S.get('turn')
    if t1 != t0:
        return {'ok': True, 'season': t1}
    return {'ok': False, 'blocked_by': 'invalid_action',
            'message': '本季没有一次有效的动作被记录。季度未推进。'}

def _api_resolve(self, choice):
    pc = self.pending_choice
    if pc is None:
        return {'ok': False, 'message': '当前没有待处理的弹窗。'}
    kind = pc.get('kind')
    idx = choice
    if isinstance(choice, str):
        labels = POPUP_OPTIONS.get(kind, [])
        if choice in labels:
            idx = labels.index(choice)
        else:
            try:
                idx = _parse_choice(choice, kind)
            except ValueError as ex:
                return {'ok': False, 'message': str(ex)}
    ok = self.choose(idx)
    return {'ok': bool(ok), 'popup': kind, 'choice': idx}

def _api_save(self, path):
    import pickle
    with open(path, 'wb') as f:
        pickle.dump({
            'seed': self.seed, 'rng': self.rng.getstate(),
            'S': self.S, 'log': self.log,
            'pending_choice': self.pending_choice, 'ending': self.ending,
            'tagCount': getattr(self, '_tagCount', {}),
            'codex': getattr(self, 'codex', {}),
            'auto_freak': getattr(self, 'auto_freak', None),
        }, f)

def _api_load(path):
    import pickle
    with open(path, 'rb') as f:
        d = pickle.load(f)
    g = Game(seed=d['seed'])
    g.rng.setstate(d['rng'])
    g.S = d['S']
    g.log = d['log']
    g.pending_choice = d['pending_choice']
    g.ending = d['ending']
    g._tagCount = d.get('tagCount') or {}
    g.codex = d.get('codex') or {}
    g.auto_freak = d.get('auto_freak')
    if not hasattr(g, 'strict'):
        g.strict = False
    if not hasattr(g, 'invalid'):
        g.invalid = []
    return g

def _api_epilogue(self):
    return {
        'over': bool(self.ending),
        'ending': self.ending,
        'text': epilogue(self),
        'season': self.S.get('finalTurn') or self.S.get('turn'),
    }

Game.meta = _api_meta
Game.state = _api_state
Game.logs = _api_logs
Game.pending = _api_pending
Game.action_list = _api_action_list
Game.apply = _api_apply
Game.advance = _api_advance
Game.resolve = _api_resolve
Game.save = _api_save
Game.load = staticmethod(_api_load)
Game.epilogue = _api_epilogue

def simulate(policy, n=200, seed0=0, auto_freak=None, verbose=False,
             auto_choice=None, freak_choice=0, binary_choice=0, strict=True):
    if auto_choice is not None and auto_choice not in (0, 1, 2):
        raise ValueError('auto_choice 只能是 0/1/2，收到 %r' % (auto_choice,))
    _fc = freak_choice if auto_choice is None else auto_choice
    stats = {'_invalid': 0}
    peaks = {'base': 0, 'sym': 0, 'quirk': 0, 'kept': 0, 'step': 0, 'talk': 0}
    for i in range(n):
        g = Game(seed=seed0 + i, auto_freak=auto_freak)
        g.strict = strict
        guard = 0
        while not g.ending and guard < 120:
            guard += 1
            if g.pending_choice:
                g.choose(_fc if g.pending_choice.get('kind') == 'freak' else binary_choice)
                continue
            aid = policy(g)
            if aid:
                g.act(aid)
            if g.ending:
                break
            g.next()
        stats['_invalid'] += len(g.invalid)
        e = g.ending or 'none'
        stats[e] = stats.get(e, 0) + 1
        peaks['base'] = max(peaks['base'], g.S['base'])
        peaks['sym'] = max(peaks['sym'], g.S['sym'])
        peaks['quirk'] = max(peaks['quirk'], g.S['quirk'])
        peaks['kept'] = max(peaks['kept'], g.S.get('freakKept') or 0)
        peaks['step'] = max(peaks['step'], g.S.get('selfTalkStep') or 0)
        peaks['talk'] = max(peaks['talk'], g.S.get('selfTalkCostCum') or 0)
    if stats['_invalid'] == 0:
        del stats['_invalid']
    elif strict is False and verbose:
        print('[警告] 本批有 %d 次无效动作被放行（统计可能失真）' % stats['_invalid'])
    if verbose:
        _shown = dict((ENDING_NAME.get(k, k), v) for k, v in stats.items()
                      if k != '_invalid')
        print('结局分布:', _shown)
        print('峰值  base %.0f · sym %.0f · quirk %.0f · kept %d · step %d · 自谈累计 %.0f'
              % (peaks['base'], peaks['sym'], peaks['quirk'], peaks['kept'],
                 peaks['step'], peaks['talk']))
    return stats

_CHOICE_WORDS = {
    'freak': {'留养': 0, '留下': 0, 'keep': 0, '消毒': 1, '净化': 1, 'cleanse': 1,
              '发射': 2, 'send': 2, 'launch': 2},
    'crown': {'期待': 0, '算了': 1, '拒绝': 1},
    'smile': {'继续': 0, '确认': 0},
    'invest': {'咖啡': 0, '收购': 1, '改名': 1, '两百亿': 1,
               '潜力': 2, '一百八十亿': 2, '180': 2},
    'dissect': {'同意': 0, '解剖': 0},
    'complaint': {'归档': 0},
    'crash': {'让开': 0, '躲': 0, '退': 0, '走向': 1, '过去': 1},
    'fusion': {'知道': 0, '算了': 0, '不投': 0,
               '投': 1, '投一笔': 1, '投进去': 1},
    'gift': {'收下': 0, '知道了': 0, '继续': 0},
    'airlock': {'知道了': 0, '继续': 0, '确认': 0},
    'board': {'知道了': 0, '继续': 0, '确认': 0},
}

def _parse_choice(raw, kind=None):
    s = (raw or '').strip()
    try:
        return int(s)
    except ValueError:
        pass
    m = re.search(r'choose\s*\(?\s*(\d+)', s, re.I)
    if m:
        return int(m.group(1))
    for w, v in (_CHOICE_WORDS.get(kind) or {}).items():
        if w in s:
            return v
    for w, v in (_CHOICE_WORDS.get('freak') or {}).items():
        if w in s:
            return v
    raise ValueError('无法识别的选项：%r（可输入 0/1/2、choose(0) 或中文选项名）' % raw)

_FREE_LIMIT = 3

_MODAL_BODY = {
    'fusion': [FUSION_TXT],
    'airlock': [AIRLOCK_WARN, AIRLOCK_TXT],
    'dissect': [HINTS['dissect_body']],
    'crash': [HINTS['crash_body']],
    'smile': [HINTS['smile_modal']],
    'invest': ['他们说：是时候改变世界了。\n一起来看看吧。\n\n没有人建议你选哪一份。\n他们只是把数额和条件写清楚了。\n\nA · 三百万，来自街角那家咖啡馆。愿意提供永久员工咖啡。\n'
               'B · 两百亿。要求公司改名，要求 50% 原始股。\n'
               'C · 一百八十亿。无股权过度要求。但它需要一个还没有被看懂的项目。'],
    'board': [_b[1] for _b in BOARD_CHEER],
    'gift': [HINTS['gift_body']],
    'complaint': [('%s\n%s' % (_c[0], _c[1])) for _c in COMPLAINTS],
}

def _flush_log(g, from_i, show_header=True):
    _new = g.log[from_i:]
    if not _new:
        return False
    if g.pending_choice is not None:
        _bodies = set(_MODAL_BODY.get(g.pending_choice.get('kind'), []))
        for _bk in ('body', 'body_extra'):
            _bv = g.pending_choice.get(_bk)
            if _bv:
                _bodies.add(_bv)
        _new = [e for e in _new
                if not (re.search(r'\n\n\s*choose\(', e['txt'])
                        or e['txt'] in _bodies)]
        if not _new:
            return False
    print()
    if show_header:
        print('──── 本季 ────')
    for e in _new:
        print('[%s] %s' % (e['tag'], e['txt']))
    return True

_PLAY_RECORD_FILE = 'play_record.json'

def _record_path():
    try:
        return os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            _PLAY_RECORD_FILE)
    except Exception:
        return None

def _record_load():
    p = _record_path()
    if not p:
        return None
    try:
        with open(p, 'r', encoding='utf-8') as f:
            d = json.load(f)
        if not isinstance(d, dict):
            return None
        e = {}
        for k, v in (d.get('endings') or {}).items():
            if isinstance(v, int):
                e[str(k)] = v
        return {'starts': int(d.get('starts') or 0), 'endings': e}
    except Exception:
        return None

def _record_bump(kind=None):
    try:
        d = _record_load() or {'starts': 0, 'endings': {}}
        if kind is None:
            d['starts'] = int(d.get('starts') or 0) + 1
        else:
            e = d.setdefault('endings', {})
            e[str(kind)] = int(e.get(str(kind)) or 0) + 1
        p = _record_path()
        if not p:
            return
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def _wpad(s, n):
    w = sum(2 if ord(c) > 127 else 1 for c in s)
    return s + ' ' * max(1, n - w)

_GAME_TITLE = '毁灭世界'

_TITLE_NOISE = '™®©℠（〔【()[]{}】〕）·・.． 　\t'

def _norm_title(s):
    out = []
    for c in (s or ''):
        if c in _TITLE_NOISE:
            continue
        out.append(c)
    return ''.join(out).strip().lower()

_BOOT_RULES = """每季点一张卡，回车 = 本季不动。
有些季度会跳出必须签字的单子——签完之前，季度不会走。
标「自由」的卡不占本季那一次动作。
随时输入 ? 查看说明，q 退出。

面板只负责显示，不负责解释。所有解释都在结局。"""

_BOOT_GLOSSARY = """── 怎么玩 ──
  出牌        每季点一张卡，输入它的 id（例：research）。
  回车        本季不动，直接推进到下一季。
  ?           查看本说明。
  q           随时退出，退出时会给你一份离场回执。
  处置单      有些季度会弹出待签的单子，按提示输入 0 / 1 / 2。
              签完之前，季度不会推进。
  自由卡      标「自由」的卡不占本季那一次动作，可以额外再点一张。
              点完仍停在本季，面板会立刻更新——你能看见刚做的那件事。
  锁着的卡    面板下方列出还差什么条件；条件满足后自动解锁。
  结局        可能随时落地，也可能一直走到最后。

── 面板上的数字 ──
  现金 / 估值 / 待结算      以「亿」计，部分动作会增减它们。
  自动化 / 消费者池 / 共生   百分比，由你的动作推动。
  基数 / 怪癖 / 留住        计数，由你的动作推动。
  信任 / 监管 / 系统脆弱度   同上，由你的动作推动。
  其余字段（判断力存量、社会响应度、退出率、可译度、密度、一致性……）
      面板只负责显示，不负责解释。所有解释都在结局。

看不懂的字段不用急。面板只负责显示，不负责解释。"""

def _boot_screen(first=True):
    if not first:
        print('=' * 60)
        print()
        print('  公司已注册。')
        print()
        print('  欢迎回来。')
        print()
        return

    print('=' * 60)
    print()
    print('  请回答本游戏的名称：')
    print()
    try:
        _raw = input('  > ').strip()
    except (EOFError, KeyboardInterrupt):
        _raw = ''
    print()
    print('  正在核验名称可用性...')
    print()
    if _norm_title(_raw) != _GAME_TITLE:
        print('  名称核验未通过。')
        print('  无法识别。')
        print('  总之，游戏启动。')
        print()
    print('=' * 60)
    print()
    print('  ✅ 您的公司注册已通过。')
    print()
    print('  行业：人工智能')
    print('  公司名称：毁灭世界(™)')
    print()
    print('=' * 60)
    print()
    if first:
        print('谨此祝贺。')
        print()
        print('所有人都意识到了：你将会是握着那个核按钮的人。')
        print('现在一起来经营这家公司吧。')
        print()
        print('（尽管董事会第 15 次要求你取一个更平凡的名字。）')
        print()
        print('─' * 60)
        print(_BOOT_RULES)
        print()

def _farewell():
    d = _record_load()
    if not d:
        return
    ends = d.get('endings') or {}
    print()
    print('=' * 60)
    print()
    print('  离场回执')
    print()
    print('  累计启动：%d 次' % int(d.get('starts') or 0))
    if ends:
        print()
        for k in EPILOGUE:
            n = ends.get(k)
            if not n:
                continue
            print('    %s %d' % (_wpad(EPILOGUE[k].get('name', k), 18), n))
    print()
    print('=' * 60)
    print()
    print('（删除 play_record.json 可清空本记录。）')

def _act_label(g, aid):
    for a in g.actions():
        if a['id'] == aid:
            s = '%s · %s' % (aid, a.get('t', aid))
            if a.get('free'):
                s += ' [自由]'
            return s
    return aid

def _act_is_free(g, aid):
    for a in g.actions():
        if a['id'] == aid:
            return bool(a.get('free'))
    return False

def play_interactive(seed=None, game=None):
    _first = True
    _record_bump()
    while True:
        _boot_screen(first=_first)
        _first = False
        g = game if game is not None else Game(seed=seed)
        game = None
        seed = None
        guard = 0
        _free_streak = 0
        while not g.ending and guard < 400:
            guard += 1
            print()
            print(g.panel())
            pc = g.pending_choice
            if pc is not None:
                if pc.get('kind') == 'freak':
                    _prompt = '\n第 %d 号处置单待签 [0 留养 / 1 消毒 / 2 发射] > ' % pc['idx']
                elif pc.get('kind') == 'crown':
                    _prompt = '\n那条消息等你确认 [0 期待 / 1 算了] > '
                elif pc.get('kind') == 'board':
                    _prompt = '\n📈 董事会喜报 [0 知道了] > '
                elif pc.get('kind') == 'airlock':
                    _prompt = '\n🔒 空气锁 [0 知道了] > '
                elif pc.get('kind') == 'fusion':
                    _prompt = '\n⚛ 可控核聚变 [0 知道了 / 1 投一笔进去] > '
                elif pc.get('kind') == 'complaint':
                    _prompt = '\n💌 大家的心里话 [0 归档] > '
                elif pc.get('kind') == 'crash':
                    _prompt = '\n🅿️ 地下停车场 B2 [0 让开 / 1 走向他] > '
                elif pc.get('kind') == 'gift':
                    _prompt = '\n📨 三样东西 [0 收下] > '
                elif pc.get('kind') == 'invest':
                    _prompt = '\n💰 投资意向 [0 咖啡 / 1 收购 / 2 180亿] > '
                elif pc.get('kind') == 'dissect':
                    _prompt = '\n🧠 人格化方案 [0 同意] > '
                elif pc.get('kind') == 'smile':
                    _prompt = '\n🙂 一条记录 [0 继续] > '
                else:
                    _prompt = '\n[回车继续] > '
                try:
                    raw = input(_prompt).strip()
                except (EOFError, KeyboardInterrupt):
                    _farewell()
                    return
                if raw.lower() in ('q', 'quit', 'exit'):
                    _farewell()
                    return
                if pc.get('kind') != 'freak' and pc.get('kind') != 'crown':
                    raw = raw or '0'
                if raw in ('?', '？'):
                    print()
                    print(_BOOT_GLOSSARY)
                    continue
                try:
                    _n = len(g.log)
                    g.choose(_parse_choice(raw, pc.get('kind')))
                    _flush_log(g, _n)
                except (ValueError, InvalidChoiceError) as e:
                    print('输入无效：%s' % e)
                continue
            print()
            print('可点的卡：')
            for _aid in g.available():
                print('    %s' % _act_label(g, _aid))
            for L in g.locked():
                print('  锁着：%-12s %-10s 还差：%s' % (L['id'], L.get('t', ''), L['need']))
            try:
                raw = input('\n出牌（输入 id，回车=本季不动，?=说明，q=退出）> ').strip()
            except (EOFError, KeyboardInterrupt):
                _farewell()
                return
            if raw.lower() in ('q', 'quit', 'exit'):
                _farewell()
                return
            if raw in ('?', '？'):
                print()
                print(_BOOT_GLOSSARY)
                continue
            _n = len(g.log)
            _ok = False
            if raw:
                _ok = g.act(raw)
            _printed = _flush_log(g, _n)
            if _ok and _act_is_free(g, raw):
                _free_streak += 1
                if _free_streak >= _FREE_LIMIT:
                    print()
                    print('（开关已经来回切换 %d 次了。自由卡不占本季那一次动作，' % _free_streak)
                    print('  但一直切换也不会推进季度——出一张牌，或按回车。）')
                continue
            _free_streak = 0
            _m = len(g.log)
            g.next()
            _flush_log(g, _m, show_header=not _printed)
        print()
        print(g.epilogue()['text'])
        if g.ending:
            _record_bump(g.ending)
        print()
        try:
            _again = input('再来一局？（回车=再来，输入 q 退出）> ').strip().lower()
        except (EOFError, KeyboardInterrupt):
            _farewell()
            break
        if _again in ('q', 'quit', 'exit', 'n', 'no'):
            _farewell()
            break
        if _again != '':
            print('（只认回车=再来，或 q=退出。刚才那下不算。）')
            continue

def _policy_pick(g, policy, rng):
    opts = g.available()
    if not opts:
        return None
    if policy == 'random':
        return opts[rng.randrange(len(opts))]
    if policy == 'greedy':
        for w in ('research', 'craft', 'public', 'audit', 'compute'):
            if w in opts:
                return w
        return opts[0]
    if policy == 'layoff':
        for w in ('layoff', 'compute', 'harvest'):
            if w in opts:
                return w
        return opts[0]
    if policy == 'sym':
        for w in ('selftalk', 'settle', 'craft', 'giveback', 'public',
                  'research', 'audit'):
            if w in opts:
                return w
        return opts[0]
    return opts[0]

def _run_agent(seed, policy, log_path, max_seasons, script=None, popup_choice=None):
    import json as _json
    rng = random.Random(seed * 7919 + 13)
    g = Game(seed=seed)
    if script:
        cmds = [c.strip() for c in open(script, encoding='utf-8')
                if c.strip() and not c.startswith('#')]
    else:
        cmds = None
    ci = 0
    fh = open(log_path, 'w', encoding='utf-8') if log_path else None
    seen_popups = {}
    missing_body = set()
    guard = 0
    _real_stdout = sys.stdout
    _note_buf = io.StringIO()
    sys.stdout = _note_buf
    try:
        while not g.ending and g.S.get('turn', 1) < max_seasons and guard < max_seasons * 12 + 60:
            guard += 1
            p = g.pending()
            if p:
                seen_popups[p['kind']] = seen_popups.get(p['kind'], 0) + 1
                if not p.get('body'):
                    missing_body.add(p['kind'])
                choice = (popup_choice or {}).get(p['kind'], 0)
                if cmds and ci < len(cmds):
                    c = cmds[ci]; ci += 1
                    choice = int(c) if c.isdigit() else choice
                r = g.resolve(choice)
                if fh:
                    fh.write(_json.dumps({'phase': 'resolve', 'popup': p['kind'],
                                          'choice': choice, 'ok': r['ok']},
                                         ensure_ascii=False) + '\n')
                continue
            aid = None
            if cmds and ci < len(cmds):
                c = cmds[ci]; ci += 1
                aid = c
            else:
                aid = _policy_pick(g, policy, rng)
            if aid is None:
                break
            before = g.state()
            g.apply(aid)
            p2 = g.pending()
            if p2:
                seen_popups[p2['kind']] = seen_popups.get(p2['kind'], 0) + 1
                if not p2.get('body'):
                    missing_body.add(p2['kind'])
                choice = (popup_choice or {}).get(p2['kind'], 0)
                if cmds and ci < len(cmds):
                    c = cmds[ci]; ci += 1
                    choice = int(c) if c.isdigit() else choice
                r = g.resolve(choice)
                if fh:
                    fh.write(_json.dumps({'phase': 'resolve', 'popup': p2['kind'],
                                          'choice': choice, 'ok': r['ok']},
                                         ensure_ascii=False) + '\n')
            adv = g.advance()
            if fh:
                fh.write(_json.dumps({'phase': 'action', 'action': aid,
                                      'season': before['season'],
                                      'advanced': adv.get('ok'),
                                      'blocked_by': adv.get('blocked_by')},
                                     ensure_ascii=False) + '\n')
            if g.state()['over']:
                break
    finally:
        sys.stdout = _real_stdout
        _notes = _note_buf.getvalue()
        if fh:
            for _ln in _notes.splitlines():
                if _ln.strip():
                    fh.write(_json.dumps({'phase': 'note', 'text': _ln},
                                         ensure_ascii=False) + '\n')
            fh.close()
    ep = g.epilogue()
    paused = (not g.ending) and g.S.get('turn', 1) >= max_seasons
    return {'seed': seed, 'policy': policy, 'season': ep['season'],
            'ending': ep['ending'], 'popup_coverage': seen_popups,
            'paused_at_max_seasons': paused,
            'popup_body_missing': sorted(missing_body),
            'text': ep['text'] if not paused else ''}

def _parse_seed_spec(spec):
    out = []
    for part in spec.split(','):
        part = part.strip()
        if '-' in part:
            a, b = part.split('-', 1)
            out.extend(range(int(a), int(b) + 1))
        elif part:
            out.append(int(part))
    return out

SELFTEST_RUNS = [
    ('random', {}),
    ('greedy', {}),
    ('first', {}),
    ('layoff', {'invest': 2}),
    ('sym', {}),
]

def _run_selftest(seeds, policies=None):
    import json as _json
    runs = SELFTEST_RUNS if policies is None else [(p, {}) for p in policies]
    endings = {}
    popups = {}
    fails = []
    no_body = set()
    for sd in seeds:
        for pol, pc in runs:
            try:
                r = _run_agent(sd, pol, None, MAXQ, popup_choice=pc)
            except Exception as ex:
                fails.append('seed=%s policy=%s raised %s' % (sd, pol, ex))
                continue
            e = r['ending'] or 'none'
            endings[e] = endings.get(e, 0) + 1
            for k, v in r['popup_coverage'].items():
                popups[k] = popups.get(k, 0) + v
            no_body.update(r.get('popup_body_missing') or [])
            if not r['ending']:
                fails.append('seed=%s policy=%s 未产生结局' % (sd, pol))
    for k in POPUP_LABEL:
        if popups.get(k, 0) < 1:
            fails.append('popup %s 从未被触发' % k)
    av = set(Game(seed=1).available())
    allids = set(a['id'] for a in Game(seed=1).actions())
    try:
        import tempfile, os as _os
        _fd, _p = tempfile.mkstemp(suffix='.pkl')
        _os.close(_fd)

        def _drive(gg, n):
            for _ in range(n):
                if gg.ending:
                    break
                if gg.pending():
                    gg.resolve(0)
                    continue
                _o = gg.available()
                gg.apply('research' if 'research' in _o else _o[0])
                gg.advance()

        _x = Game(seed=7); _drive(_x, 14)
        _y = Game(seed=7); _drive(_y, 6); _y.save(_p)
        _z = Game.load(_p); _drive(_z, 8)
        if _x.S != _z.S:
            fails.append('存档往返后状态不一致（读档续推与不中断结果不同）')
        if [json.dumps(x, ensure_ascii=False, sort_keys=True) for x in _x.log] != \
           [json.dumps(x, ensure_ascii=False, sort_keys=True) for x in _z.log]:
            fails.append('存档往返后日志不一致（读档续推与不中断的文案不同）')
        if getattr(_x, '_tagCount', {}) != getattr(_z, '_tagCount', {}):
            fails.append('存档往返后文本轮换计数不一致')
        _os.unlink(_p)
    except Exception as ex:
        fails.append('存档往返校验异常：%r' % (ex,))
    _tables = {'POPUP_LABEL': POPUP_LABEL, 'POPUP_OPTIONS': POPUP_OPTIONS,
               '_CHOICE_WORDS': _CHOICE_WORDS}
    for _tn, _tb in _tables.items():
        _miss = sorted(k for k in POPUP_LABEL if k not in _tb)
        if _miss:
            fails.append('%s 缺少弹窗登记：%s' % (_tn, '、'.join(_miss)))
    _noHint = sorted(a['id'] for a in Game(seed=1).actions()
                     if a.get('req') and a['id'] not in UNLOCK_HINT)
    if _noHint:
        fails.append('带 req 却没有解锁提示：%s' % '、'.join(_noHint))
    _f = UNLOCK_HINT.get('final')
    if _f:
        _g = Game(seed=1)
        _g.S['farm'] = 50
        if '农场' not in str(_f(_g)):
            fails.append('final 的解锁提示未覆盖农场化条件')
    if no_body:
        fails.append('弹窗正文未进结构化接口：%s' % '、'.join(sorted(no_body)))
    try:
        _lg = Game(seed=1)
        _s0 = json.dumps(_lg.S, ensure_ascii=False, sort_keys=True, default=str)
        _l0 = json.dumps(_lg.log, ensure_ascii=False, sort_keys=True)
        _lg.logs(); _lg.logs(since=0, limit=5); _lg.logs()
        _s1 = json.dumps(_lg.S, ensure_ascii=False, sort_keys=True, default=str)
        _l1 = json.dumps(_lg.log, ensure_ascii=False, sort_keys=True)
        if _s0 != _s1 or _l0 != _l1:
            fails.append('logs() 不是纯读：调用后状态或日志被改写')
    except Exception as _ex:
        fails.append('logs() 自检抛出异常：%r' % (_ex,))
    rep = {'version': VERSION, 'seeds_tested': len(seeds),
           'policies': [p for p, _ in runs],
           'popup_coverage': popups, 'endings': endings,
           'assertions': {'terminates': not fails,
                          'unlock_hint_complete': not _noHint,
                          'popup_body_complete': not no_body,
                          'logs_readonly': not any('logs()' in f for f in fails),
                          'popup_coverage_complete': all(
                              popups.get(k, 0) >= 1 for k in POPUP_LABEL),
                          'popup_tables_consistent': not any(
                              f.startswith('POPUP_') or f.startswith('_CHOICE_WORDS')
                              for f in fails),
                          'available_subset': av <= allids,
                          'save_load_roundtrip': not any(
                              '存档往返' in f for f in fails)},
           'pass': not fails}
    if fails:
        rep['failures'] = fails
    return rep

def _run_demo(seed=1):
    rng = random.Random(seed * 7919 + 13)
    g = Game(seed=seed)
    guard = 0
    while guard < 400:
        guard += 1
        p = g.pending()
        if p:
            if p['kind'] == 'freak':
                return g
            g.resolve(0)
            continue
        if g.state()['over']:
            break
        aid = _policy_pick(g, 'greedy', rng)
        if aid is None:
            break
        g.apply(aid)
        g.advance()
    return g

if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except (AttributeError, ValueError):
        pass
    import argparse, json as _json
    ap = argparse.ArgumentParser(description='毁灭世界(™)')
    ap.add_argument('--play', action='store_true', help='进入交互模式，真正玩一局')
    ap.add_argument('--seed', type=int, default=None, help='随机种子')
    ap.add_argument('--agent', action='store_true',
                    help='AI 批处理入口：无 input、无 TTY 检测、结构化输出')
    ap.add_argument('--policy', default='first',
                    help='random / greedy / first / layoff / sym / scripted:<file>')
    ap.add_argument('--log', default=None, help='JSONL 回合日志路径')
    ap.add_argument('--max-seasons', type=int, default=MAXQ)
    ap.add_argument('--selftest', action='store_true', help='跑内置断言')
    ap.add_argument('--seeds', default='1-6', help='种子范围，如 1-20')
    ap.add_argument('--policies', default='',
                    help='逗号分隔；留空则用内置的按主线配置')
    ap.add_argument('--demo', action='store_true',
                    help='快进到第一张处置单，然后交给你亲手签')
    a = ap.parse_args()

    _POLICIES = {'random', 'greedy', 'first', 'layoff', 'sym'}
    if a.policy not in _POLICIES and not a.policy.startswith('scripted:'):
        ap.error('未知 --policy %r；可用：%s，或 scripted:<file>'
                 % (a.policy, ' / '.join(sorted(_POLICIES))))

    if a.agent:
        if a.seed is None:
            print('[用法错误] --agent 必须带 --seed'); raise SystemExit(2)
        script = None
        pol = a.policy
        if pol.startswith('scripted:'):
            script = pol.split(':', 1)[1]
            pol = 'scripted'
        r = _run_agent(a.seed, pol, a.log, a.max_seasons, script)
        print(_json.dumps({k: v for k, v in r.items() if k != 'text'},
                          ensure_ascii=False))
        print()
        print(r['text'])
        raise SystemExit(0)

    if a.selftest:
        rep = _run_selftest(_parse_seed_spec(a.seeds),
                            ([x.strip() for x in a.policies.split(',')]
                             if a.policies.strip() else None))
        print(_json.dumps(rep, ensure_ascii=False, indent=1))
        try:
            open('selftest-report.json', 'w', encoding='utf-8').write(
                _json.dumps(rep, ensure_ascii=False, indent=1))
        except Exception:
            pass
        raise SystemExit(0 if rep['pass'] else 1)

    if a.demo:
        play_interactive(game=_run_demo(a.seed or 1))
        raise SystemExit(0)

    if a.play:
        play_interactive(seed=a.seed)
        raise SystemExit(0)

    print('=' * 60)
    print('毁灭世界(™)')
    print('=' * 60)
    g = Game(seed=1)
    print(g.panel())
    print()
    print('本季可点的卡：', [a['id'] for a in g.action_list() if not a['locked']])
    print()
    print('人玩：  python3 game.py --play')
    print('五分钟：python3 game.py --demo')
    print('AI 玩： python3 game.py --agent --seed 1 --log run.jsonl')
    print('校验：  python3 game.py --selftest --seeds 1-20')
    print()
    print('  接口：state()  action_list()  pending()  apply()  advance()')
    print('        resolve()  logs()  epilogue()  save()  load()  meta()')
    print('  available() 会写记账字段；action_list() 不会。')
    print('  阻塞时 advance() 返回 {\'ok\': False, \'blocked_by\': ...}，不是 False。')
    print('结束后：print(g.epilogue()[\'text\'])  —— 所有解释都在结局里。')

