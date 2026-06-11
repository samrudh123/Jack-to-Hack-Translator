class SymbolTable:
    def __init__(self):
        self.class_scope = {}
        self.subroutine_scope = {}
        self.index_counters = {
            'static': 0,
            'field': 0,
            'arg': 0,
            'var': 0
        }

    def reset(self):
        self.subroutine_scope = {}
        self.index_counters['arg'] = 0
        self.index_counters['var'] = 0

    def define(self, name, type, kind):
        if kind in ['static', 'field']:
            self.class_scope[name] = (type, kind, self.index_counters[kind])
        else:
            self.subroutine_scope[name] = (type, kind, self.index_counters[kind])
        self.index_counters[kind] += 1
    
    def varCount(self, kind):
        return self.index_counters[kind]
    
    def kindOf(self, name):
        if name in self.subroutine_scope:
            return self.subroutine_scope[name][1]
        elif name in self.class_scope:
            return self.class_scope[name][1]
        else:
            return None
        
    def typeOf(self, name):
        if name in self.subroutine_scope:
            return self.subroutine_scope[name][0]
        elif name in self.class_scope:
            return self.class_scope[name][0]
        else:
            return None
    
    def indexOf(self, name):
        if name in self.subroutine_scope:
            return self.subroutine_scope[name][2]
        elif name in self.class_scope:
            return self.class_scope[name][2]
        else:
            return None
