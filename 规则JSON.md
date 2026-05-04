报文顶层
最顶层由以下内容构成：
- 固有类：属性、方法
- 牌型：
- 对局流程
- 结算流程
{
 "classes": {
         "player": {
                 "default_properties": {},
                 "user_properties": {},
                 "methods": {
                         "method1": {
                                 "parameters": {
                                         "param1": {
                                                 "type": "int"
                                         },
                                         "param2": {
                                                 "type": "int"
                                         },
                                 },
                                 "returns": "int",
                                 "flow": {
                                         "1": {
                                                 ...
                                         },
                                         ...
                                 }
                         },
                         ...
                 }
         },
         "card": {
                 ...
         },
         "table": {
         
         }
 },
 "cardsets": {
         "1": {
                 "name": "test",
                 "properties": {
                         "prop1": {
                                 "type": "int",
                                 "default": 0
                         }, 
                         "prop2":{
                                 "type": "enum",
                                 "default": 0,
                                 "config": [
                                         {
                                                 "display": "Enum1",
                                                 "value": 0
                                         }, 
                                         {
                                                 "display": "Enum2",
                                                 "value": 1
                                         }
                                 ]
                         }
                 },
                 "build_flow": {
                         "1": {
                                 "type": 16,
                                 "content": {...}
                         }
                 },
                 "compare_flow": {
                     "1": {
                                 "type": ...,
                                 "content": {...}
                         }
                 }
                 "successors": ["2", "3", "4"]
         },
         "2": {
                 ...
         }
 },
 "match_flow": {
         "1": {
                 "type": ...
                 "content": ...
         },
         ...
 }
 "end_flow": {
         "1": {
                 "type": ...
                 "content": ...
         },
         ...
 }
}
有关所有的流程图
仅有以下这个特殊约定：
- "1"对应的一定是开始节点那个组件。由其作为起点，即可遍历流程图，建立流程。
有关类型
考虑到扩展用户自定类功能的可能，此处我们选择用名称来标识类型，例如 "int", "enum" 这样。
有关枚举量
顶层
{
        "classes": {},
        "cardsets": {},
        "match_flow": {},
        "end_flow": {}
}
对应类、牌型、对局流程和结算流程的内容。
对局流程、结算流程部分，直接存放所有涉及的组件。
属性的表示
"prop2": { // 名称
         "type": "enum", // 类型
         "default": 0, // 默认值
         "config": [ // 仅对于enum类型有，设置其字面量和实际值
                 {
                         "display": "Enum1",
                         "value": 0
                 }, 
                 {
                         "display": "Enum2",
                         "value": 1
                 }
         ]
}
类（classes）
{
        "player": {
        
        },
        "card": {
        
        },
        "table": {
        
        }
}
类似<class_name>: {} 的形式。
对于每个类内部：
"player": {
         "default_properties": {
             "prop1": {}
         }, // 默认属性
         "user_properties": {
                  "prop1": {}
         }, // 用户自定属性
         "methods": {} // 方法
 }
需要注意的是，由平台提供的集合类型的默认属性，例如牌桌的卡牌池、玩家集合，玩家的手牌集合，不在json中给出。
方法的表示
"method1": {   // 名称
         "parameters": { // 参数
                 "param1": {
                         "type": "int"
                 },
                 "param2": {
                         "type": "int"
                 },
         },
         "returns": "int", // 类型，如果无返回值，则设为null
         "flow": {
                 "1": {
                         ...
                 },
                 ...
         }
 }
牌型（cardsets）
"cardsets": {
         "1": { // 规则1
                 ...
         },
         "2": { // 规则2
                 ...
         }
 }
牌型内部的结构：
"1": {
                 "name": "test", // 规则名称
                 "properties": { // 用户设定的规则属性
                         "prop1": {
                                 "type": "int",
                                 "default": 0
                         }, 
                         "prop2": {
                                 "type": "enum",
                                 "default": 0,
                                 "config": [
                                         {
                                                 "display": "Enum1",
                                                 "value": 0
                                         }, 
                                         {
                                                 "display": "Enum2",
                                                 "value": 1
                                         }
                                 ]
                         }
                 },
                 "build_flow": { // 牌型构建流程
                         "1": {
                                 "type": 16,
                                 "content": {...}
                         }
                 },
                 "compare_flow": { // 牌型内部比较流程
                     "1": {
                                 "type": ...,
                                 "content": {...}
                         }
                 }
                 "successors": ["2", "3", "4"] // 牌型间关系，"1"优先级高于牌型2,3,4
         }
组件
执行组件
方法调用组件：对于一个选定的对象，执行对象的某个方法。可以单独放在流程图中，如果方法有返回值，还可以放在赋值组件的右侧。
"1": {
    "type": 1,
    "content": {
      "object": "hash",
      "method": "name",
      "parameter": ["param1", "param2", "param3"], // "ordinal num of a specified rvalue component"
      "hasReturn": 0, // 0 = false, 1 = true
      "next": "ordinal of a component"
    }
  }
集合排序组件：集合是给定了元素类型的；对于对象，需要规定排序依据属性的优先顺序，以及按某属性排序的升降序。对于整数类型属性，按照整数值排序；对于枚举类型属性，按照枚举类型实际值排序；对于排序优先级相等的情况，元素次序认为是未定义行为，实际行为取决于选择的后端实现。
"1": {
    "type": 2,
    "content": {
      "properties": [
        {
          "name": "name of property, descending",
          "order": 0 // 0 = descending, 1 = ascending
        },
        {
          "name": "name of property, ascending",
          "order": 1
        }
      ],
      "next": "ordinal of a component"
    }
  }
对象选择组件：这个组件暂且留着不实现，当占位符，预留 type id = 3。
赋值组件：左侧为一个属性访问组件，右侧为一个值组件/运算组件。两侧类型应该相同。
"1": {
    "type": 4,
    "content": {
      "component": "ordinal num of the specified property access component",
      "rvalue": "ordinal num of the specified rvalue component",
      "next": "ordinal of a component"
    }
  }
值组件
集合访问组件：选定一个集合，按 Index 访问一个集合的第 Index 个元素。Index 中可以为一个值组件，也可为一个运算组件，要求类型是整数。

集合一定是某个对象的属性。因此，接收当前视图内一个属性选择组件的编号，以对某个集合做标识

TODO
字段名
取值类型
例子
描述
set
Property

一个属性选择组件的编号
index
Rvalue

ordinal num of the specified rvalue component
"1": {
    "type": 5,
    "content": {
      "selection": "当前视图内, 一个属性选择组件的编号",
      "index": "ordinal num of the specified rvalue component"
    }
  }
属性访问组件：访问一个选定对象，或某个组件的某个属性

属性选择组件支持以下操作：
- 从一个对象里面选属性；
- 从一个组件中选属性
- 自某个集合的Index，选取一个对象，然后再选属性；此时直接插入一个集合访问组件，在对象选框的位置上

对应给出operator和ident，对应关系：
- operator = 0：从一个对象中选取，ident表示对象的唯一标识符
- operator = 1：从一个组件中选，ident表示该视图中，组件的编号
- operator = 2：连接一个集合访问组件，ident表示该集合访问组件的编号

"1": {
    "type": 6,
    "content": {
      "operator": 0
      "ident": "an identifier",
      "property": "name of property"
    }
  }
集合大小组件：返回集合内元素数量
"1": {
    "type": 7,
    "content": {
      "selection": "当前视图内，一个属性访问组件的编号"
    }
  }
常数组件：一个整数值
"1": {
    "type": 8,
    "content": {
      "value": 114514
    }
  }
枚举常量组件：需要搭配赋值组件使用，从赋值左侧枚举量的取值中，选一个可能的取值
"1": {
    "type": 9,
    "content": {
      "value": 114
    }
  }
方法调用组件：同“执行组件”部分的方法调用组件是同一个组件。其值为方法的返回值，在这再提一次，仅作归类之用。
运算组件
算数运算组件：加减乘除模，运算符两侧为整数类型的值组件，或运算组件。对于算出浮点的情况，规定向下取整。
"10": {
    "type": 10,
    "content": {
      "operator": 0, // 0 = +, 1 = -, 2 = *, 3 = /, 4 = %
      "lval": "ordinal num of the specified lval component",
      "rval": "ordinal num of the specified rval component"
    }
  }
逻辑组件
集合逻辑组件：存在/任意，后接一个逻辑组件
"1": {
    "type": 11,
    "content": {
      "operator": 0, // 0 = exists, 1 = any
      "set": "当前视图内，一个属性访问组件的编号",
      "component": "ordinal num of the specified logical component"
    }
  }
双目逻辑运算组件：与、或，用于连接比较组件
"1": {
    "type": 12,
    "content": {
      "operator": 0, // 0 = and, 1 = or
      "lval": "ordinal num of the specified logical component",
      "rval": "ordinal num of the specified logical component"
    }
  }
单目逻辑运算组件：非，对逻辑组件的返回值取反
"1": {
    "type": 13,
    "content": {
      "component": "ordinal num of the specified logical component"
    }
  }
比较组件：等于/大于等于/小于等于/大于/小于比较，符号两侧为整数/枚举量类型的值组件
"1": {
    "type": 14,
    "content": {
      "operator": 0, // 0 = "==", 1 = ">", 2 = "<", 3 = ">=", 4 = "<="
      "lval": "ordinal num of the specified lval component",
      "rval": "ordinal num of the specified rval component"
    }
  }
牌型判断组件：左侧传入牌组，右侧传入一个牌规则中规定的牌型。
"1": {
    "type": 15,
    "content": {
      "card_set": "ordinal of a specified card set",
      "card_rule": "ordinal num of a specified card rule"
    }
  }
控制流组件
条件转移组件：接受一个逻辑组件，作为条件判断；出度为2，分别对应是/否的执行流转移方向。
"1": {
    "type": 16,
    "content": {
      "condition": "ordinal num of a comparison component",
      "next_true": "ordinal num of a component",
      "next_false": "ordinal num of a component"
    }
  }
对局流程
控制流组件（额外）：
开始节点。表示游戏开始，“牌桌”这一固有单例作为该组件的属性，在流程图内可以用类似于访问对象属性的方法，对其进行访问。有且只能有一个，固定在流程图内。
"1": {
    "type": 17,
    "content": {
      "next": "ordinal of a component"
    }
  }
结束节点。到达此节点后，进入结算流程。
"1": {
    "type": 18,
    "content": null
  }
用户操作组件：
洗牌组件：对牌桌的卡牌池进行随机排序。
"1": {
    "type": 19,
    "content": {
      "next": "ordinal of a component"  
    }
  }
发牌组件：向当前出牌者发牌，牌从牌桌的卡牌池属性中取。可指定发牌的属性组合，属性取值范围，以及发牌的张数。
"1": {
    "type": 20,
    "content": {
      "prop_pair": [
        {
          "prop_name": "prop1",
          "lower_bound": 0,
          "upper_bound": 114
        },
        {
          "prop_name": "prop2",
          "lower_bound": 0,
          "upper_bound": 114
        }
      ]
    },
    "count": 17,
    "next": "ordinal of a component" 
  }
出牌组件：通知牌桌的当前出牌者，根据上一轮打出的牌组/上一轮是谁打出的牌，按照牌型规则（规则内/规则之间的比较见上文）进行出牌。对应会更新用户的卡牌池属性。返回用户出的牌组，不出牌则返回一个空集。
"1": {
    "type": 21,
    "content": {
          "timer": 30,
      "next": "ordinal of a component"
    }
  }
动作组件：通知牌桌的当前出牌者，由组件内设置好的枚举选项，做出选择。用户选择不受上一轮用户选择的影响。返回用户做出的选择。
"1": {
    "type": 22,
    "content": {
      "options": [
        {
          "name": "Name of the option",
          "value": "Actual value of the enum"
        },
        {
          "name": "Name of the option",
          "value": "Actual value of the enum"
        }
      ]，
      "timer": 30,
      "next": "ordinal of a component"
    }
  }
- 出牌组件、动作组件内部，需自动记录上一次成功执行用户操作时，对应的用户 在用户集合中的index，以及执行的结果（牌集/枚举值），作为该组件的属性。流程图内可以用类似于访问对象属性的方法，访问这类组件的这两个属性。
- 需要用户操作的出牌、动作组件，均可设定时间限制，也可不限制。
结算流程
结算开始节点：表示结算开始。该组件提供一个“玩家”属性，代指对局中任意一个玩家。在流程图内可以用类似于访问对象属性的方法，对这一属性进行访问。有且只能有一个，固定在流程图内。
"1": {
    "type": 23,
    "content": {
      "next": "ordinal of a component"
    }
  }
结算结束组件：表示结算结束。该组件具有“胜/负”两种属性选项，用户通过指定这一属性，完成对玩家胜负的判断。流程图中至少有一个。
"1": {
    "type": 24,
    "content": {
      "result": 0 // 0 = lose, 1 = win
    }
  }
方法流程
方法开始组件：起到起始节点的作用。传入的参数、以及本类型的一个对象，作为该组件的属性，全局可使用类似于访问对象属性的方法，对其进行访问。有且仅有一个，固定在流程图内。
"1": {
    "type": 25,
    "content": {
      "next": "ordinal of a component"
    }
  }
方法返回组件：起到return语句的作用。该组件具有一个“返回值”属性，用于设定表达方法的返回值是什么。
"1": {
    "type": 26,
    "content": {
      "return": 114
    }
  }
牌型构建
初始牌组组件：起到起始节点的作用，提供一个“传入牌组”属性。全局可使用类似于访问对象属性的方法，访问传入的牌组。有且仅有一个，固定在流程图内。
"1": {
    "type": 27,
    "content": {
      "next": "ordinal of a component"
    }
  }
匹配组件：起到“返回匹配结果，以及牌型属性此时取值的作用”。返回的匹配结果，与返回的牌型属性取值，作为该组件可配置的属性存在。返回牌型取值仅在选择返回匹配结果为真时可设置。至少有一个
"1": {
    "type": 28,
    "content": {
      "result": 1, // 0 = 匹配失败，1 = 匹配成功
      "properties": {
        "prop1": 0,
        "prop2": 1
      }
    }
  }
牌型内比较
提供两个额外的控制流组件：
比较开始组件：起到起始节点的作用，提供以下属性：牌型A、牌型B。全局可使用类似于访问对象属性的方法，访问这两个牌型的属性。有且仅有一个，固定在流程图内。
"1": {
    "type": 29,
    "content": {
      "next": "ordinal of a component"
    }
  }
比较返回组件：起到return语句的作用。该组件具有A,B两个可选的返回值，指示牌型A，或者是B的优先级更高。至少有一个。
"30": {
    "type": 30,
    "content": {
      "result": 0 // 0 = A, 1 = B
    }
  }
